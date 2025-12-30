import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_session
from app.schemas import SessionCreate, SessionResponse, MessageResponse
from app.models import Session as SessionModel

router = APIRouter(prefix="/api/session", tags=["Session"])


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    data: SessionCreate,
    session: AsyncSession = Depends(get_async_session),
):
    """Create a new user session with optional TTL."""
    # Generate unique session ID
    session_id = secrets.token_urlsafe(32)

    # Calculate expiration
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=data.ttl_seconds)

    # Create session
    session_entry = SessionModel(
        session_id=session_id,
        data=data.data,
        expires_at=expires_at,
    )
    session.add(session_entry)
    await session.commit()
    await session.refresh(session_entry)

    return SessionResponse(
        session_id=session_entry.session_id,
        data=session_entry.data,
        expires_at=session_entry.expires_at,
        created_at=session_entry.created_at,
    )


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get a session by ID."""
    result = await session.execute(
        select(SessionModel).where(SessionModel.session_id == session_id)
    )
    entry = result.scalar_one_or_none()

    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found"
        )

    # Check if expired
    if entry.expires_at < datetime.now(timezone.utc):
        await session.delete(entry)
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' has expired"
        )

    return SessionResponse(
        session_id=entry.session_id,
        data=entry.data,
        expires_at=entry.expires_at,
        created_at=entry.created_at,
    )


@router.delete("/{session_id}", response_model=MessageResponse)
async def delete_session(
    session_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Delete a session by ID."""
    result = await session.execute(
        delete(SessionModel)
        .where(SessionModel.session_id == session_id)
        .returning(SessionModel.session_id)
    )
    await session.commit()

    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found"
        )

    return MessageResponse(message=f"Session '{session_id}' deleted successfully")
