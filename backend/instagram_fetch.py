"""
Lấy metadata công khai từ URL Instagram.

Chiến lược (lần lượt thử):
1. Nếu có FACEBOOK_APP_ACCESS_TOKEN -> dùng oEmbed chính thức của Facebook Graph API.
2. Fallback: fetch HTML public của post -> bóc Open Graph meta tags
   (og:title, og:description, og:image) bằng BeautifulSoup.

Lưu ý: Instagram chặn nhiều đối với non-logged-in scraping. Module này
chỉ làm best-effort. Caption đôi khi không lấy được — khi đó vẫn gửi URL
+ phần text lấy được sang LLM để extract.
"""
from __future__ import annotations

import re
import json
from typing import Optional, Tuple, Dict, Any
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from .config import settings


INSTAGRAM_HOSTS = {"instagram.com", "www.instagram.com", "m.instagram.com"}
VALID_PATH_PREFIXES = ("/p/", "/reel/", "/reels/", "/tv/")

USER_AGENT = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)


def validate_instagram_url(url: str) -> Tuple[bool, str]:
    """Trả về (ok, normalized_url_or_error_msg)."""
    if not url or not isinstance(url, str):
        return False, "URL trống"
    url = url.strip()
    try:
        parsed = urlparse(url)
    except Exception:
        return False, "URL không hợp lệ"

    if parsed.scheme not in ("http", "https"):
        return False, "URL phải bắt đầu bằng http:// hoặc https://"

    host = (parsed.netloc or "").lower()
    if host not in INSTAGRAM_HOSTS:
        return False, f"Không phải URL Instagram (host={host})"

    path = parsed.path or ""
    if not any(path.startswith(prefix) for prefix in VALID_PATH_PREFIXES):
        return False, "URL phải là post (/p/), reel (/reel/), hoặc IGTV (/tv/)"

    # Bỏ query string và trailing slash để chuẩn hóa
    normalized = f"https://www.instagram.com{path.rstrip('/')}/"
    return True, normalized


async def fetch_via_oembed(url: str, access_token: str) -> Optional[Dict[str, Any]]:
    """
    Gọi Facebook Graph API oEmbed endpoint cho Instagram.
    Cần FACEBOOK_APP_ACCESS_TOKEN (App ID|App Secret).
    Trả về dict raw JSON hoặc None nếu lỗi.
    """
    endpoint = "https://graph.facebook.com/v18.0/instagram_oembed"
    params = {
        "url": url,
        "access_token": access_token,
        "omitscript": "true",
    }
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(endpoint, params=params)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


async def fetch_html_metadata(url: str) -> Optional[Dict[str, Any]]:
    """
    Fallback: tải HTML public của post và bóc Open Graph + caption nếu có.
    """
    headers = {
        "User-Agent": USER_AGENT,
        "Accept-Language": "vi,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=headers) as client:
            r = await client.get(url)
        if r.status_code != 200 or not r.text:
            return None
        html = r.text
    except Exception:
        return None

    soup = BeautifulSoup(html, "html.parser")
    meta: Dict[str, Any] = {}

    def og(prop: str) -> Optional[str]:
        tag = soup.find("meta", attrs={"property": prop})
        if tag and tag.get("content"):
            return tag["content"]
        tag = soup.find("meta", attrs={"name": prop})
        if tag and tag.get("content"):
            return tag["content"]
        return None

    meta["title"] = og("og:title")
    meta["description"] = og("og:description")
    meta["image"] = og("og:image")
    meta["site_name"] = og("og:site_name")

    # Thử lấy author/username từ og:title hoặc URL
    title = meta.get("title") or ""
    m = re.search(r"@([\w.]+)", title)
    if m:
        meta["author_username"] = m.group(1)

    # Thử lấy caption từ <script type="application/ld+json"> nếu có
    caption = None
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            data = json.loads(script.string or "{}")
        except Exception:
            continue
        if isinstance(data, dict):
            for key in ("caption", "articleBody", "description", "name"):
                val = data.get(key)
                if isinstance(val, str) and val.strip():
                    caption = val
                    break
        if caption:
            break

    if not caption:
        # Cố gắng tìm caption embed trong meta og:description
        # Format thường là: "X likes, Y comments - @user on Date: \"caption text\""
        desc = meta.get("description") or ""
        m2 = re.search(r":\s*[\"“](.+?)[\"”]", desc, re.DOTALL)
        if m2:
            caption = m2.group(1).strip()
        elif desc:
            caption = desc

    meta["caption"] = caption
    return meta


def build_text_for_llm(meta: Dict[str, Any]) -> str:
    """Ghép các trường text có thể có thành 1 đoạn cho LLM."""
    parts = []
    if meta.get("title"):
        parts.append(f"Tiêu đề: {meta['title']}")
    if meta.get("author_username"):
        parts.append(f"Tác giả: @{meta['author_username']}")
    if meta.get("caption"):
        parts.append(f"Caption:\n{meta['caption']}")
    elif meta.get("description"):
        parts.append(f"Mô tả:\n{meta['description']}")
    return "\n\n".join(parts).strip()


async def fetch_instagram(url: str) -> Dict[str, Any]:
    """
    Trả về dict:
    {
      "ok": bool,
      "normalized_url": str,
      "metadata": {...},
      "text": str,
      "method": "oembed" | "html" | "none",
      "warning": str | None
    }
    """
    ok, normalized_or_err = validate_instagram_url(url)
    if not ok:
        return {
            "ok": False,
            "normalized_url": url,
            "metadata": {},
            "text": "",
            "method": "none",
            "warning": normalized_or_err,
        }
    normalized = normalized_or_err

    # 1) oEmbed (nếu có token)
    if settings.FACEBOOK_APP_ACCESS_TOKEN:
        oembed = await fetch_via_oembed(normalized, settings.FACEBOOK_APP_ACCESS_TOKEN)
        if oembed:
            meta = {
                "title": oembed.get("title"),
                "author_username": oembed.get("author_name"),
                "author_url": oembed.get("author_url"),
                "thumbnail_url": oembed.get("thumbnail_url"),
                "provider_name": oembed.get("provider_name"),
                "html": oembed.get("html"),
                "caption": oembed.get("title"),  # IG oEmbed thường để caption ở title
            }
            return {
                "ok": True,
                "normalized_url": normalized,
                "metadata": meta,
                "text": build_text_for_llm(meta),
                "method": "oembed",
                "warning": None,
            }

    # 2) HTML fallback
    meta = await fetch_html_metadata(normalized)
    if meta:
        text = build_text_for_llm(meta)
        warning = None
        if not text:
            warning = (
                "Không lấy được caption từ Instagram. "
                "Có thể post yêu cầu đăng nhập hoặc đã bị Instagram giới hạn truy cập."
            )
        return {
            "ok": True,
            "normalized_url": normalized,
            "metadata": meta,
            "text": text,
            "method": "html",
            "warning": warning,
        }

    return {
        "ok": False,
        "normalized_url": normalized,
        "metadata": {},
        "text": "",
        "method": "none",
        "warning": (
            "Không thể lấy metadata từ Instagram. URL có thể là private, "
            "đã bị xóa, hoặc bị giới hạn. Anh có thể paste caption thủ công vào ô 'Phân tích từ text'."
        ),
    }
