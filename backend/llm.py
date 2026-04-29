"""
AI provider abstraction.

Hỗ trợ:
- minimax  (mặc định, dùng Minimax native API hoặc OpenAI-compatible)
- openai
- gemini   (Google Generative AI SDK)
- ollama   (OpenAI-compatible)
- lmstudio (OpenAI-compatible)
- custom   (tùy chỉnh base_url + api_key)

Tất cả đều trả về 1 dict tuân theo schema RecipeData (Vietnamese).
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional

from .config import settings


SYSTEM_PROMPT = """Bạn là trợ lý trích xuất công thức nấu ăn từ văn bản (caption Instagram, mô tả món ăn, ghi chú).
Nhiệm vụ: phân tích văn bản đầu vào và trả về JSON đúng schema dưới đây, BẰNG TIẾNG VIỆT.

NGUYÊN TẮC TUYỆT ĐỐI:
1. CHỈ trả về JSON thuần, KHÔNG markdown, KHÔNG ```json fence, KHÔNG giải thích.
2. KHÔNG bịa số liệu cụ thể (ví dụ "200g thịt") nếu văn bản không nói rõ. Khi không có định lượng, để "amount": null.
3. Tất cả nội dung text (name, category, cuisine, steps, notes, ingredients.name, missingInfo) phải VIẾT TIẾNG VIỆT.
4. Nếu thông tin trong văn bản quá ít/không đủ làm công thức, đặt confidence thấp (0.0 - 0.4) và liệt kê các thiếu sót vào missingInfo.
5. difficulty CHỈ được là 1 trong: "Dễ", "Trung bình", "Khó", hoặc null.
6. servings là số (number) hoặc null. cookTimeMinutes là số nguyên phút hoặc null.
7. steps là mảng string ngắn gọn, mỗi step là 1 bước.

SCHEMA BẮT BUỘC:
{
  "name": string | null,
  "category": string | null,
  "cuisine": string | null,
  "servings": number | null,
  "cookTimeMinutes": number | null,
  "difficulty": "Dễ" | "Trung bình" | "Khó" | null,
  "ingredients": [{ "name": string, "amount": string | null }],
  "steps": [string],
  "notes": string | null,
  "confidence": number (0.0 - 1.0),
  "missingInfo": [string]
}
"""


USER_PROMPT_TEMPLATE = """Nguồn: {source_url}

Văn bản lấy được:
\"\"\"
{text}
\"\"\"

Hãy phân tích và trả về JSON công thức theo schema. Nhớ:
- Trả về JSON thuần (không markdown).
- Tiếng Việt.
- Không bịa định lượng nếu không có.
- Nếu không đủ thông tin, đặt confidence thấp và giải thích trong missingInfo."""


def _empty_recipe(reason: str) -> Dict[str, Any]:
    return {
        "name": None,
        "category": None,
        "cuisine": None,
        "servings": None,
        "cookTimeMinutes": None,
        "difficulty": None,
        "ingredients": [],
        "steps": [],
        "notes": None,
        "confidence": 0.0,
        "missingInfo": [reason],
    }


def _extract_json(text: str) -> Optional[Dict[str, Any]]:
    """Bóc JSON từ phản hồi LLM (kể cả khi có ```json fence)."""
    if not text:
        return None
    text = text.strip()

    # Loại bỏ ```json ... ``` fences
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1)

    # Tìm khối {...} đầu tiên cân bằng ngoặc
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    end = -1
    for i, ch in enumerate(text[start:], start=start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end < 0:
        return None
    candidate = text[start:end]
    try:
        return json.loads(candidate)
    except Exception:
        # Thử thay smart quotes
        try:
            return json.loads(candidate.replace("“", '"').replace("”", '"').replace("’", "'"))
        except Exception:
            return None


def _normalize_recipe(data: Dict[str, Any]) -> Dict[str, Any]:
    """Đảm bảo output đúng schema, fill default nếu thiếu key."""
    out = {
        "name": data.get("name"),
        "category": data.get("category"),
        "cuisine": data.get("cuisine"),
        "servings": data.get("servings"),
        "cookTimeMinutes": data.get("cookTimeMinutes") or data.get("cook_time_minutes"),
        "difficulty": data.get("difficulty"),
        "ingredients": [],
        "steps": [],
        "notes": data.get("notes"),
        "confidence": 0.0,
        "missingInfo": [],
    }
    # ingredients
    ings = data.get("ingredients") or []
    if isinstance(ings, list):
        for it in ings:
            if isinstance(it, dict):
                name = it.get("name")
                if name and isinstance(name, str):
                    out["ingredients"].append({
                        "name": name.strip(),
                        "amount": (it.get("amount") if isinstance(it.get("amount"), (str, type(None))) else str(it.get("amount"))),
                    })
            elif isinstance(it, str):
                out["ingredients"].append({"name": it.strip(), "amount": None})

    # steps
    steps = data.get("steps") or []
    if isinstance(steps, list):
        for s in steps:
            if isinstance(s, str) and s.strip():
                out["steps"].append(s.strip())
            elif isinstance(s, dict):
                txt = s.get("text") or s.get("step") or s.get("description")
                if isinstance(txt, str) and txt.strip():
                    out["steps"].append(txt.strip())

    # confidence
    try:
        conf = float(data.get("confidence", 0.0))
        out["confidence"] = max(0.0, min(1.0, conf))
    except Exception:
        out["confidence"] = 0.0

    # missingInfo
    miss = data.get("missingInfo") or data.get("missing_info") or []
    if isinstance(miss, list):
        out["missingInfo"] = [str(m) for m in miss if m]

    # difficulty whitelist
    if out["difficulty"] not in ("Dễ", "Trung bình", "Khó", None):
        out["difficulty"] = None

    # numeric coercion
    try:
        if out["servings"] is not None:
            out["servings"] = float(out["servings"])
    except Exception:
        out["servings"] = None
    try:
        if out["cookTimeMinutes"] is not None:
            out["cookTimeMinutes"] = int(float(out["cookTimeMinutes"]))
    except Exception:
        out["cookTimeMinutes"] = None

    return out


# ===== Provider implementations =====

def _call_openai_compatible(api_key: str, base_url: str, model: str, system: str, user: str) -> str:
    """Dùng openai SDK cho mọi provider OpenAI-compatible (OpenAI, Minimax, Ollama, LM Studio, custom)."""
    from openai import OpenAI

    client = OpenAI(api_key=api_key or "not-needed", base_url=base_url)
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.2,
    )
    return resp.choices[0].message.content or ""


def _call_gemini(api_key: str, model: str, system: str, user: str) -> str:
    import google.generativeai as genai

    genai.configure(api_key=api_key)
    gen_model = genai.GenerativeModel(
        model_name=model,
        system_instruction=system,
    )
    resp = gen_model.generate_content(
        user,
        generation_config={
            "temperature": 0.2,
            "response_mime_type": "application/json",
        },
    )
    return resp.text or ""


# ===== Public entry =====

def call_provider_raw(text: str, source_url: Optional[str] = None) -> str:
    """
    Goi AI provider va tra ve raw response (chua parse JSON).
    De debug.
    Raise exception neu loi.
    """
    user_prompt = USER_PROMPT_TEMPLATE.format(
        source_url=source_url or "(không có)",
        text=(text or "").strip(),
    )

    provider = (settings.AI_PROVIDER or "minimax").lower()

    if provider == "minimax":
        if not settings.MINIMAX_API_KEY:
            raise RuntimeError("Chưa cấu hình MINIMAX_API_KEY trong file .env.")
        return _call_openai_compatible(
            api_key=settings.MINIMAX_API_KEY,
            base_url=settings.MINIMAX_BASE_URL,
            model=settings.MINIMAX_MODEL,
            system=SYSTEM_PROMPT,
            user=user_prompt,
        )
    elif provider == "openai":
        if not settings.OPENAI_API_KEY:
            raise RuntimeError("Chưa cấu hình OPENAI_API_KEY trong file .env.")
        return _call_openai_compatible(
            api_key=settings.OPENAI_API_KEY,
            base_url="https://api.openai.com/v1",
            model=settings.OPENAI_MODEL,
            system=SYSTEM_PROMPT,
            user=user_prompt,
        )
    elif provider == "gemini":
        if not settings.GEMINI_API_KEY:
            raise RuntimeError("Chưa cấu hình GEMINI_API_KEY trong file .env.")
        return _call_gemini(
            api_key=settings.GEMINI_API_KEY,
            model=settings.GEMINI_MODEL,
            system=SYSTEM_PROMPT,
            user=user_prompt,
        )
    elif provider == "ollama":
        return _call_openai_compatible(
            api_key="ollama",
            base_url=settings.OLLAMA_BASE_URL,
            model=settings.OLLAMA_MODEL,
            system=SYSTEM_PROMPT,
            user=user_prompt,
        )
    elif provider == "lmstudio":
        return _call_openai_compatible(
            api_key="lm-studio",
            base_url=settings.LMSTUDIO_BASE_URL,
            model=settings.LMSTUDIO_MODEL,
            system=SYSTEM_PROMPT,
            user=user_prompt,
        )
    elif provider == "custom":
        if not settings.CUSTOM_BASE_URL or not settings.CUSTOM_MODEL:
            raise RuntimeError("Chưa cấu hình CUSTOM_BASE_URL/CUSTOM_MODEL trong .env.")
        return _call_openai_compatible(
            api_key=settings.CUSTOM_API_KEY or "not-needed",
            base_url=settings.CUSTOM_BASE_URL,
            model=settings.CUSTOM_MODEL,
            system=SYSTEM_PROMPT,
            user=user_prompt,
        )
    else:
        raise RuntimeError(f"AI_PROVIDER không hợp lệ: {provider}")


def parse_and_normalize(raw: str) -> Dict[str, Any]:
    """Parse raw response thanh dict + normalize. Tra ve _empty_recipe neu fail."""
    if not raw or not raw.strip():
        return _empty_recipe("AI tra ve rong (empty response).")
    parsed = _extract_json(raw)
    if not parsed:
        return _empty_recipe(
            f"AI tra ve khong dung JSON. Phan hoi goc (rut gon): {raw[:200]!r}"
        )
    return _normalize_recipe(parsed)


def analyze_recipe(text: str, source_url: Optional[str] = None) -> Dict[str, Any]:
    """
    Gọi AI provider hiện tại và trả về dict RecipeData (đã normalize).
    Wrapper an toàn — bắt mọi exception và trả về _empty_recipe.
    """
    if not text or not text.strip():
        return _empty_recipe("Không có văn bản đầu vào để phân tích.")

    provider = (settings.AI_PROVIDER or "minimax").lower()
    try:
        raw = call_provider_raw(text, source_url)
    except Exception as e:
        return _empty_recipe(f"Lỗi khi gọi AI provider ({provider}): {e}")

    return parse_and_normalize(raw)
