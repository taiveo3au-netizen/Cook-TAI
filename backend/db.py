"""
SQLite database với SQLModel.
2 bảng: Recipe (đã duyệt) và RecipeDraft (chưa duyệt).
"""
from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field, create_engine, Session

from .config import settings


class RecipeDraft(SQLModel, table=True):
    """Công thức nháp - chưa được người dùng duyệt."""
    id: Optional[int] = Field(default=None, primary_key=True)
    source_url: str = Field(index=True)
    source_caption: Optional[str] = None  # text gốc lấy từ Instagram
    source_metadata_json: Optional[str] = None  # JSON metadata gốc
    image_url: Optional[str] = None  # og:image / thumbnail từ Instagram

    # Recipe data (lưu dạng JSON string)
    recipe_json: str  # toàn bộ JSON theo schema spec

    confidence: float = 0.0
    status: str = Field(default="pending", index=True)  # pending | rejected
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Recipe(SQLModel, table=True):
    """Công thức đã duyệt."""
    id: Optional[int] = Field(default=None, primary_key=True)
    source_url: Optional[str] = Field(default=None, index=True)
    image_url: Optional[str] = None  # thumbnail từ Instagram (cache)

    # Recipe data
    recipe_json: str  # toàn bộ JSON theo schema spec

    name: Optional[str] = Field(default=None, index=True)  # cache để tìm kiếm
    category: Optional[str] = Field(default=None, index=True)
    cuisine: Optional[str] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# Engine - hỗ trợ SQLite (local) và Postgres (cloud)
def _normalize_db_url(url: str) -> str:
    # Một số PaaS (Heroku, Railway cũ) dùng "postgres://" — SQLAlchemy yêu cầu "postgresql://".
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url


_db_url = _normalize_db_url(settings.DATABASE_URL)
connect_args = {"check_same_thread": False} if _db_url.startswith("sqlite") else {}
engine = create_engine(_db_url, echo=False, connect_args=connect_args, pool_pre_ping=True)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
