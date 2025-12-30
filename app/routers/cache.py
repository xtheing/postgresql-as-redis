from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_session
from app.schemas import CacheEntryCreate, CacheEntryResponse, MessageResponse
from app.services.cache_service import CacheService
from app.models import CacheEntry

router = APIRouter(prefix="/api/cache", tags=["Cache"])


@router.get("/{key}")
async def get_cache(
    key: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get a value from cache by key."""
    result = await session.execute(
        select(CacheEntry).where(CacheEntry.key == key)
    )
    entry = result.scalar_one_or_none()

    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cache key '{key}' not found or expired"
        )

    # Check if expired
    from datetime import datetime, timezone
    if entry.expires_at and entry.expires_at < datetime.now(timezone.utc):
        await session.delete(entry)
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cache key '{key}' not found or expired"
        )

    return {"key": entry.key, "value": entry.value, "expires_at": entry.expires_at, "created_at": entry.created_at}


@router.post("", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def set_cache(
    data: CacheEntryCreate,
    session: AsyncSession = Depends(get_async_session),
):
    """Set a value in cache with optional TTL."""
    await CacheService.set(session, data.key, data.value, data.ttl_seconds)
    return MessageResponse(message=f"Cache key '{data.key}' set successfully")


@router.delete("/{key}", response_model=MessageResponse)
async def delete_cache(
    key: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Delete a cache entry by key."""
    deleted = await CacheService.delete(session, key)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cache key '{key}' not found"
        )
    return MessageResponse(message=f"Cache key '{key}' deleted successfully")


@router.delete("", response_model=MessageResponse)
async def clear_cache(
    session: AsyncSession = Depends(get_async_session),
):
    """Clear all cache entries."""
    count = await CacheService.clear(session)
    return MessageResponse(message=f"Cleared {count} cache entries")
