"""
FastAPI app - Recipe Manager.

Endpoints (theo spec):
  POST   /api/import/instagram
  POST   /api/ai/analyze-recipe
  GET    /api/recipes/drafts
  GET    /api/recipes/drafts/{id}
  POST   /api/recipes/drafts/{id}/approve
  POST   /api/recipes/drafts/{id}/reject
  GET    /api/recipes
  GET    /api/recipes/{id}
  PUT    /api/recipes/{id}
  DELETE /api/recipes/{id}

Endpoint phụ:
  GET    /api/health
  POST   /api/ai/test       # gọi AI provider 1 lần để verify config
  POST   /api/ai/test/raw   # giống /test nhưng tra ve raw response de debug

Frontend tinh duoc mount tai "/" (folder ../frontend).
"""
from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Depends, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, select

from .config import settings, auth_enabled
from .db import engine, init_db, get_session, Recipe, RecipeDraft
from .schemas import (
    ImportInstagramRequest, ImportInstagramResponse,
    AnalyzeRecipeRequest,
    ApproveDraftRequest, RejectDraftRequest,
    UpdateRecipeRequest,
    RecipeData, DraftResponse, RecipeResponse,
)
from .auth import BasicAuthMiddleware
from . import instagram_fetch
from . import llm


app = FastAPI(title="Recipe Manager", version="1.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(BasicAuthMiddleware)


@app.on_event("startup")
def on_startup():
    init_db()


def _draft_to_response(d: RecipeDraft) -> DraftResponse:
    try:
        recipe = RecipeData(**json.loads(d.recipe_json))
    except Exception:
        recipe = RecipeData()
    return DraftResponse(
        id=d.id,
        source_url=d.source_url,
        source_caption=d.source_caption,
        image_url=d.image_url,
        recipe=recipe,
        status=d.status,
        created_at=d.created_at.isoformat(),
        updated_at=d.updated_at.isoformat(),
    )


def _recipe_to_response(r: Recipe) -> RecipeResponse:
    try:
        recipe = RecipeData(**json.loads(r.recipe_json))
    except Exception:
        recipe = RecipeData()
    return RecipeResponse(
        id=r.id,
        source_url=r.source_url,
        image_url=r.image_url,
        recipe=recipe,
        created_at=r.created_at.isoformat(),
        updated_at=r.updated_at.isoformat(),
    )


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "ai_provider": settings.AI_PROVIDER,
        "ai_model": _current_model_name(),
        "auth_enabled": auth_enabled(),
        "db": "postgres" if settings.DATABASE_URL.startswith(("postgres://", "postgresql://")) else "sqlite",
        "time": datetime.utcnow().isoformat(),
    }


def _current_model_name() -> str:
    p = (settings.AI_PROVIDER or "minimax").lower()
    if p == "minimax":  return settings.MINIMAX_MODEL
    if p == "openai":   return settings.OPENAI_MODEL
    if p == "gemini":   return settings.GEMINI_MODEL
    if p == "ollama":   return settings.OLLAMA_MODEL
    if p == "lmstudio": return settings.LMSTUDIO_MODEL
    if p == "custom":   return settings.CUSTOM_MODEL or "(custom)"
    return "(unknown)"


@app.post("/api/ai/test")
def test_ai():
    """Goi AI provider voi 1 prompt nho de verify config. Tra ve KEM raw response."""
    start = time.time()
    sample_text = (
        "Banh canh ca loc - mon Nam Bo. Nguyen lieu: ca loc, banh canh, hanh la. "
        "Cach lam: luoc ca, ranh xuong, nau nuoc dung, them banh canh."
    )
    debug = {"raw_response": None, "raw_error": None}
    try:
        # Goi raw de lay raw response truoc khi parse JSON
        raw = llm.call_provider_raw(sample_text, source_url="(test)")
        debug["raw_response"] = (raw or "")[:1500]  # cat ngan
        result = llm.parse_and_normalize(raw)
        elapsed_ms = int((time.time() - start) * 1000)
        ok = bool(result.get("name") or result.get("ingredients") or result.get("steps"))
        return {
            "ok": ok,
            "provider": settings.AI_PROVIDER,
            "model": _current_model_name(),
            "elapsed_ms": elapsed_ms,
            "result": result,
            "debug": debug,
            "error": None if ok else (
                "AI khong tra ve content du dung. "
                "Xem 'debug.raw_response' de biet AI tra loi gi."
            ),
        }
    except Exception as e:
        debug["raw_error"] = f"{type(e).__name__}: {e}"
        return {
            "ok": False,
            "provider": settings.AI_PROVIDER,
            "model": _current_model_name(),
            "elapsed_ms": int((time.time() - start) * 1000),
            "result": None,
            "debug": debug,
            "error": str(e),
        }


@app.post("/api/import/instagram", response_model=ImportInstagramResponse)
async def import_instagram(req: ImportInstagramRequest, session: Session = Depends(get_session)):
    fetched = await instagram_fetch.fetch_instagram(req.url)
    if not fetched["ok"]:
        raise HTTPException(status_code=400, detail=fetched.get("warning") or "Khong xu ly duoc URL Instagram.")

    normalized_url = fetched["normalized_url"]
    text = fetched["text"]
    metadata = fetched["metadata"]
    warning = fetched.get("warning")
    image_url = metadata.get("image") or metadata.get("thumbnail_url")

    if text:
        recipe_dict = llm.analyze_recipe(text=text, source_url=normalized_url)
    else:
        recipe_dict = {
            "name": None, "category": None, "cuisine": None, "servings": None,
            "cookTimeMinutes": None, "difficulty": None, "ingredients": [],
            "steps": [], "notes": None, "confidence": 0.0,
            "missingInfo": ["Khong lay duoc caption tu Instagram. Hay paste caption thu cong vao o Phan tich tu text."],
        }

    draft = RecipeDraft(
        source_url=normalized_url,
        source_caption=text,
        source_metadata_json=json.dumps(metadata, ensure_ascii=False),
        image_url=image_url,
        recipe_json=json.dumps(recipe_dict, ensure_ascii=False),
        confidence=float(recipe_dict.get("confidence", 0.0)),
        status="pending",
    )
    session.add(draft)
    session.commit()
    session.refresh(draft)

    return ImportInstagramResponse(
        draft_id=draft.id,
        source_url=normalized_url,
        fetched_text=text,
        fetched_metadata=metadata,
        image_url=image_url,
        recipe=RecipeData(**recipe_dict),
        warning=warning,
    )


@app.post("/api/ai/analyze-recipe")
async def analyze_recipe(req: AnalyzeRecipeRequest, session: Session = Depends(get_session)):
    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="Can cung cap text de phan tich.")

    recipe_dict = llm.analyze_recipe(text=req.text, source_url=req.source_url)

    draft = RecipeDraft(
        source_url=req.source_url or "(manual)",
        source_caption=req.text,
        source_metadata_json=None,
        recipe_json=json.dumps(recipe_dict, ensure_ascii=False),
        confidence=float(recipe_dict.get("confidence", 0.0)),
        status="pending",
    )
    session.add(draft)
    session.commit()
    session.refresh(draft)

    return {
        "draft_id": draft.id,
        "source_url": draft.source_url,
        "recipe": recipe_dict,
    }


@app.get("/api/recipes/drafts", response_model=List[DraftResponse])
def list_drafts(session: Session = Depends(get_session)):
    drafts = session.exec(
        select(RecipeDraft)
        .where(RecipeDraft.status == "pending")
        .order_by(RecipeDraft.created_at.desc())
    ).all()
    return [_draft_to_response(d) for d in drafts]


@app.get("/api/recipes/drafts/{draft_id}", response_model=DraftResponse)
def get_draft(draft_id: int, session: Session = Depends(get_session)):
    d = session.get(RecipeDraft, draft_id)
    if not d:
        raise HTTPException(status_code=404, detail="Khong tim thay draft.")
    return _draft_to_response(d)


@app.post("/api/recipes/drafts/{draft_id}/approve", response_model=RecipeResponse)
def approve_draft(
    draft_id: int,
    req: Optional[ApproveDraftRequest] = Body(default=None),
    session: Session = Depends(get_session),
):
    d = session.get(RecipeDraft, draft_id)
    if not d:
        raise HTTPException(status_code=404, detail="Khong tim thay draft.")

    if req is not None and req.recipe is not None:
        recipe_dict = req.recipe.model_dump()
    else:
        try:
            recipe_dict = json.loads(d.recipe_json)
        except Exception:
            recipe_dict = {}

    recipe = Recipe(
        source_url=d.source_url,
        image_url=d.image_url,
        recipe_json=json.dumps(recipe_dict, ensure_ascii=False),
        name=recipe_dict.get("name"),
        category=recipe_dict.get("category"),
        cuisine=recipe_dict.get("cuisine"),
    )
    session.add(recipe)
    session.delete(d)
    session.commit()
    session.refresh(recipe)
    return _recipe_to_response(recipe)


@app.post("/api/recipes/drafts/{draft_id}/reject")
def reject_draft(
    draft_id: int,
    req: Optional[RejectDraftRequest] = Body(default=None),
    session: Session = Depends(get_session),
):
    d = session.get(RecipeDraft, draft_id)
    if not d:
        raise HTTPException(status_code=404, detail="Khong tim thay draft.")
    session.delete(d)
    session.commit()
    return {"ok": True, "deleted_id": draft_id, "reason": (req.reason if req else None)}


@app.get("/api/recipes", response_model=List[RecipeResponse])
def list_recipes(session: Session = Depends(get_session)):
    rows = session.exec(select(Recipe).order_by(Recipe.created_at.desc())).all()
    return [_recipe_to_response(r) for r in rows]


@app.get("/api/recipes/{recipe_id}", response_model=RecipeResponse)
def get_recipe(recipe_id: int, session: Session = Depends(get_session)):
    r = session.get(Recipe, recipe_id)
    if not r:
        raise HTTPException(status_code=404, detail="Khong tim thay cong thuc.")
    return _recipe_to_response(r)


@app.put("/api/recipes/{recipe_id}", response_model=RecipeResponse)
def update_recipe(
    recipe_id: int,
    req: UpdateRecipeRequest,
    session: Session = Depends(get_session),
):
    r = session.get(Recipe, recipe_id)
    if not r:
        raise HTTPException(status_code=404, detail="Khong tim thay cong thuc.")

    recipe_dict = req.recipe.model_dump()
    r.recipe_json = json.dumps(recipe_dict, ensure_ascii=False)
    r.name = recipe_dict.get("name")
    r.category = recipe_dict.get("category")
    r.cuisine = recipe_dict.get("cuisine")
    r.updated_at = datetime.utcnow()
    session.add(r)
    session.commit()
    session.refresh(r)
    return _recipe_to_response(r)


@app.delete("/api/recipes/{recipe_id}")
def delete_recipe(recipe_id: int, session: Session = Depends(get_session)):
    r = session.get(Recipe, recipe_id)
    if not r:
        raise HTTPException(status_code=404, detail="Khong tim thay cong thuc.")
    session.delete(r)
    session.commit()
    return {"ok": True, "deleted_id": recipe_id}


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    def serve_index():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.get("/manifest.json")
    def serve_manifest():
        return FileResponse(str(FRONTEND_DIR / "manifest.json"))

    @app.get("/sw.js")
    def serve_sw():
        return FileResponse(str(FRONTEND_DIR / "sw.js"))

    @app.get("/icon-192.png")
    def serve_icon_192():
        p = FRONTEND_DIR / "icon-192.png"
        if p.exists():
            return FileResponse(str(p))
        raise HTTPException(404)

    @app.get("/icon-512.png")
    def serve_icon_512():
        p = FRONTEND_DIR / "icon-512.png"
        if p.exists():
            return FileResponse(str(p))
        raise HTTPException(404)
