from typing import Any
from uuid import UUID
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import QueueItem


class QueueService:
    """Service for queue operations with SKIP LOCKED for concurrent consumers."""

    @staticmethod
    async def enqueue(session: AsyncSession, payload: dict[str, Any]) -> QueueItem:
        """Add an item to the queue."""
        item = QueueItem(payload=payload)
        session.add(item)
        await session.commit()
        await session.refresh(item)
        return item

    @staticmethod
    async def dequeue(session: AsyncSession) -> QueueItem | None:
        """
        Dequeue an item using SKIP LOCKED for concurrent safe operation.
        Multiple consumers can call this simultaneously without conflicts.
        """
        # Use SKIP LOCKED to skip rows already locked by other consumers
        result = await session.execute(
            select(QueueItem)
            .where(QueueItem.status == "pending")
            .order_by(QueueItem.created_at)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        item = result.scalar_one_or_none()

        if item is None:
            return None

        # Update status to processing
        item.status = "processing"
        await session.commit()
        await session.refresh(item)
        return item

    @staticmethod
    async def complete(
        session: AsyncSession, item_id: UUID, status: str = "completed"
    ) -> bool:
        """Mark a queue item as completed or failed."""
        result = await session.execute(
            update(QueueItem)
            .where(QueueItem.id == item_id)
            .values(status=status)
            .returning(QueueItem.id)
        )
        await session.commit()
        return result.scalar_one_or_none() is not None

    @staticmethod
    async def get_size(session: AsyncSession) -> int:
        """Get the current queue size (pending items only)."""
        result = await session.execute(
            select(func.count(QueueItem.id)).where(QueueItem.status == "pending")
        )
        return result.scalar() or 0

    @staticmethod
    async def get_status(session: AsyncSession, item_id: UUID) -> str | None:
        """Get the status of a queue item."""
        result = await session.execute(
            select(QueueItem.status).where(QueueItem.id == item_id)
        )
        return result.scalar_one_or_none()
