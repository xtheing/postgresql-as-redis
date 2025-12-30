from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_session
from app.schemas import QueueItemCreate, QueueItemResponse, QueueItemDequeueResponse, MessageResponse
from app.services.queue_service import QueueService

router = APIRouter(prefix="/api/queue", tags=["Queue"])


@router.post("/enqueue", response_model=QueueItemResponse, status_code=status.HTTP_201_CREATED)
async def enqueue(
    data: QueueItemCreate,
    session: AsyncSession = Depends(get_async_session),
):
    """Add an item to the queue."""
    item = await QueueService.enqueue(session, data.payload)
    return QueueItemResponse(
        id=item.id,
        payload=item.payload,
        status=item.status,
        created_at=item.created_at,
    )


@router.post("/dequeue", response_model=QueueItemDequeueResponse)
async def dequeue(
    session: AsyncSession = Depends(get_async_session),
):
    """
    Dequeue an item from the queue.
    Uses SKIP LOCKED for concurrent-safe operation across multiple consumers.
    """
    item = await QueueService.dequeue(session)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Queue is empty"
        )
    return QueueItemDequeueResponse(
        id=item.id,
        payload=item.payload,
        status=item.status,
    )


@router.get("/size", response_model=dict[str, int])
async def get_queue_size(
    session: AsyncSession = Depends(get_async_session),
):
    """Get the current queue size (pending items only)."""
    size = await QueueService.get_size(session)
    return {"size": size}


@router.post("/{item_id}/complete", response_model=MessageResponse)
async def complete_item(
    item_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Mark a queue item as completed."""
    from uuid import UUID
    success = await QueueService.complete(session, UUID(item_id), "completed")
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Queue item '{item_id}' not found"
        )
    return MessageResponse(message=f"Item '{item_id}' marked as completed")
