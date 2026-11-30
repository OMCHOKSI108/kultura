import logging
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import UserModel, ApiKeyModel
from services.auth import get_current_user, generate_api_key

logger = logging.getLogger("kultura.routers.api_keys")
router = APIRouter(prefix="/api/auth/api-keys", tags=["api_keys"])


class ApiKeyResponse(BaseModel):
    id: str
    key_name: str
    key_prefix: str
    is_active: bool
    monthly_budget_usd: Optional[float] = None
    current_month_spend_usd: float = 0.0
    created_at: str
    last_used_at: Optional[str] = None
    raw_key: Optional[str] = None  # Populated only on creation


class CreateApiKeyRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=128, description="Human readable label for the API key")
    monthly_budget_usd: Optional[float] = Field(None, ge=0.0, description="Optional monthly spend cap in USD")


@router.get("", response_model=List[ApiKeyResponse])
async def list_user_api_keys(
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Lists all active API keys belonging to the authenticated user."""
    from services.economics import get_api_key_month_spend

    stmt = (
        select(ApiKeyModel)
        .where(ApiKeyModel.user_id == current_user.id)
        .order_by(ApiKeyModel.created_at.desc())
    )
    res = await db.execute(stmt)
    keys = res.scalars().all()

    results = []
    for k in keys:
        spend = await get_api_key_month_spend(db, k.id)
        results.append(
            ApiKeyResponse(
                id=k.id,
                key_name=k.key_name,
                key_prefix=k.key_prefix,
                is_active=k.is_active,
                monthly_budget_usd=k.monthly_budget_usd,
                current_month_spend_usd=round(spend, 6),
                created_at=k.created_at.isoformat(),
                last_used_at=k.last_used_at.isoformat() if k.last_used_at else None,
                raw_key=None,
            )
        )
    return results


@router.post("", response_model=ApiKeyResponse, status_code=status.HTTP_201_CREATED)
async def create_user_api_key(
    req: CreateApiKeyRequest,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Creates a new secure API Key (e.g. for Cursor, Claude Code, Cline, Continue, Aider).
    The full raw_key is only returned ONCE in this response.
    """
    from config import settings
    raw_key, key_prefix, hashed_key = generate_api_key()
    budget = req.monthly_budget_usd
    if budget is None and settings.DEFAULT_KEY_MONTHLY_BUDGET_USD > 0:
        budget = settings.DEFAULT_KEY_MONTHLY_BUDGET_USD

    new_key = ApiKeyModel(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        key_name=req.name.strip(),
        key_prefix=key_prefix,
        hashed_key=hashed_key,
        is_active=True,
        monthly_budget_usd=budget if (budget is not None and budget > 0) else None,
    )
    db.add(new_key)
    await db.commit()
    await db.refresh(new_key)

    logger.info(f"Generated new API key '{new_key.key_name}' ({new_key.key_prefix}...) for user '{current_user.username}'.")

    return ApiKeyResponse(
        id=new_key.id,
        key_name=new_key.key_name,
        key_prefix=new_key.key_prefix,
        is_active=new_key.is_active,
        monthly_budget_usd=new_key.monthly_budget_usd,
        current_month_spend_usd=0.0,
        created_at=new_key.created_at.isoformat(),
        last_used_at=None,
        raw_key=raw_key,
    )


@router.delete("/{key_id}")
async def revoke_user_api_key(
    key_id: str,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Revokes and deletes an API key."""
    stmt = select(ApiKeyModel).where(ApiKeyModel.id == key_id)
    res = await db.execute(stmt)
    key = res.scalar_one_or_none()

    if not key:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found.")

    if key.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this API key.")

    await db.delete(key)
    await db.commit()

    logger.info(f"Revoked API key '{key.key_name}' ({key.id}) for user '{current_user.username}'.")
    return {"message": f"API key '{key.key_name}' has been permanently revoked."}
