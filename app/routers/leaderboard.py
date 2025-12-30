from typing import cast
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_async_session
from app.schemas import ScoreUpdate, LeaderboardEntryResponse, LeaderboardListResponse, MessageResponse
from app.models import LeaderboardEntry

router = APIRouter(prefix="/api/leaderboard", tags=["Leaderboard"])


@router.post("/score", response_model=MessageResponse)
async def update_score(
    data: ScoreUpdate,
    session: AsyncSession = Depends(get_async_session),
):
    """Update a user's score in the leaderboard."""
    # Check if user exists
    result = await session.execute(
        select(LeaderboardEntry).where(LeaderboardEntry.user_id == data.user_id)
    )
    entry = result.scalar_one_or_none()

    if entry:
        # Update existing entry
        entry.score = data.score
    else:
        # Create new entry
        entry = LeaderboardEntry(user_id=data.user_id, score=data.score)
        session.add(entry)

    await session.commit()
    return MessageResponse(message=f"Score updated for user '{data.user_id}'")


@router.get("/{user_id}", response_model=LeaderboardEntryResponse)
async def get_user_score(
    user_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get a user's score and rank."""
    # Get user entry
    result = await session.execute(
        select(LeaderboardEntry).where(LeaderboardEntry.user_id == user_id)
    )
    entry = result.scalar_one_or_none()

    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User '{user_id}' not found in leaderboard"
        )

    # Get rank (count of users with higher score + 1)
    rank_result = await session.execute(
        select(func.count())
        .select_from(LeaderboardEntry)
        .where(LeaderboardEntry.score > entry.score)
    )
    rank = cast(int, rank_result.scalar()) + 1

    return LeaderboardEntryResponse(
        user_id=entry.user_id,
        score=entry.score,
        rank=rank,
    )


@router.get("/top/{n}", response_model=LeaderboardListResponse)
async def get_top_scores(
    n: int,
    session: AsyncSession = Depends(get_async_session),
):
    """Get the top N scores from the leaderboard."""
    result = await session.execute(
        select(LeaderboardEntry)
        .order_by(LeaderboardEntry.score.desc())
        .limit(n)
    )
    entries = result.scalars().all()

    return LeaderboardListResponse(
        entries=[
            LeaderboardEntryResponse(
                user_id=entry.user_id,
                score=entry.score,
                rank=idx + 1,
            )
            for idx, entry in enumerate(entries)
        ]
    )
