"""G2: Per-brand configuration endpoints (tone, allowed actions, supported languages)."""

from typing import List

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.db.repository import Repository

router = APIRouter(prefix="/api/brands", tags=["brands"])


class BrandConfigUpdate(BaseModel):
    brand_name: str
    tone: str = Field(default="friendly_concise", pattern="^(friendly_concise|formal|empathetic)$")
    allowed_actions: List[str]
    supported_languages: List[str]


@router.get("")
def list_brands():
    repo = Repository()
    return {"items": repo.list_brands()}


@router.put("/{brand_id}")
def update_brand(brand_id: str, payload: BrandConfigUpdate):
    repo = Repository()
    updated = repo.upsert_brand(
        brand_id=brand_id,
        brand_name=payload.brand_name,
        tone=payload.tone,
        allowed_actions=payload.allowed_actions,
        supported_languages=payload.supported_languages,
    )
    return updated
