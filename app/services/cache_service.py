from datetime import datetime, timedelta, timezone
from typing import Any
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CacheEntry


class CacheService:
    """Service for cache operations using UNLOGGED table."""

    @staticmethod
    async def get(session: AsyncSession, key: str) -> dict[str, Any] | None:
        """Get a value from cache by key. Returns None if not found or expired."""
        result = await session.execute(
            select(CacheEntry).where(CacheEntry.key == key)
        )
        entry = result.scalar_one_or_none()

        if entry is None:
            return None

        # Check if expired
        if entry.expires_at and entry.expires_at < datetime.now(timezone.utc):
            await session.delete(entry)
            await session.commit()
            return None

        return entry.value

    @staticmethod
    async def set(
        session: AsyncSession,
        key: str,
        value: dict[str, Any],
        ttl_seconds: int | None = None,
    ) -> None:
        """Set a value in cache with optional TTL."""
        # Check if entry exists
        result = await session.execute(
            select(CacheEntry).where(CacheEntry.key == key)
        )
        entry = result.scalar_one_or_none()

        expires_at = None
        if ttl_seconds:
            expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)

        if entry:
            # Update existing entry
            entry.value = value
            entry.expires_at = expires_at
        else:
            # Create new entry
            entry = CacheEntry(key=key, value=value, expires_at=expires_at)
            session.add(entry)

        await session.commit()

    @staticmethod
    async def delete(session: AsyncSession, key: str) -> bool:
        """Delete a cache entry by key. Returns True if deleted, False if not found."""
        result = await session.execute(
            delete(CacheEntry).where(CacheEntry.key == key).returning(CacheEntry.key)
        )
        await session.commit()
        return result.scalar_one_or_none() is not None

    @staticmethod
    async def clear(session: AsyncSession) -> int:
        """Clear all cache entries. Returns number of entries deleted."""
        result = await session.execute(
            delete(CacheEntry).returning(CacheEntry.key)
        )
        await session.commit()
        return len(result.all())

    @staticmethod
    async def clean_expired(session: AsyncSession) -> int:
        """Clean up expired cache entries. Returns number of entries deleted."""
        result = await session.execute(
            delete(CacheEntry).where(
                CacheEntry.expires_at < datetime.now(timezone.utc)
            ).returning(CacheEntry.key)
        )
        await session.commit()
        return len(result.all())
