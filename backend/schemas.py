"""
Pydantic schemas cho API request/response.
"""
from typing import List, Optional, Literal
from pydantic import BaseModel, Field


# ===== Recipe schema (theo spec) =====

class Ingredient(BaseModel):
    name: str
    amount: Optional[str] = None


class RecipeData(BaseModel):
    """Schema chuẩn của 1 công thức theo spec."""
    name: Optional[str] = None
    category: Optional[str] = None
    cuisine: Optional[str] = None
    servings: Optional[float] = None
    cookTimeMinutes: Optional[int] = None
    difficulty: Optional[Literal["Dễ", "Trung bình", "Khó"]] = None
    ingredients: List[Ingredient] = Field(default_factory=list)
    steps: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    confidence: float = 0.0
    missingInfo: List[str] = Field(default_factory=list)


# ===== Request bodies =====

class ImportInstagramRequest(BaseModel):
    url: str


class AnalyzeRecipeRequest(BaseModel):
    """Phân tích thủ công khi đã có text."""
    text: str
    source_url: Optional[str] = None


class ApproveDraftRequest(BaseModel):
    """Khi duyệt có thể kèm theo bản chỉnh sửa."""
    recipe: Optional[RecipeData] = None  # nếu có nghĩa là user đã sửa


class RejectDraftRequest(BaseModel):
    reason: Optional[str] = None


class UpdateRecipeRequest(BaseModel):
    recipe: RecipeData


# ===== Response models =====

class DraftResponse(BaseModel):
    id: int
    source_url: str
    source_caption: Optional[str] = None
    image_url: Optional[str] = None
    recipe: RecipeData
    status: str
    created_at: str
    updated_at: str


class RecipeResponse(BaseModel):
    id: int
    source_url: Optional[str] = None
    image_url: Optional[str] = None
    recipe: RecipeData
    created_at: str
    updated_at: str


class ImportInstagramResponse(BaseModel):
    draft_id: int
    source_url: str
    fetched_text: str
    fetched_metadata: dict
    image_url: Optional[str] = None
    recipe: RecipeData
    warning: Optional[str] = None
