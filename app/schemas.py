from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field


# Cache Schemas
class CacheEntryCreate(BaseModel):
    """Schema for creating a cache entry."""
    key: str
    value: dict
    ttl_seconds: int | None = None


class CacheEntryResponse(BaseModel):
    """Schema for cache entry response."""
    key: str
    value: dict
    expires_at: datetime | None
    created_at: datetime


# Queue Schemas
class QueueItemCreate(BaseModel):
    """Schema for creating a queue item."""
    payload: dict


class QueueItemResponse(BaseModel):
    """Schema for queue item response."""
    id: UUID
    payload: dict
    status: str
    created_at: datetime


class QueueItemDequeueResponse(BaseModel):
    """Schema for dequeued item response."""
    id: UUID
    payload: dict
    status: str


# Leaderboard Schemas
class ScoreUpdate(BaseModel):
    """Schema for updating score."""
    user_id: str
    score: int


class LeaderboardEntryResponse(BaseModel):
    """Schema for leaderboard entry response."""
    user_id: str
    score: int
    rank: int | None = None


class LeaderboardListResponse(BaseModel):
    """Schema for leaderboard list response."""
    entries: list[LeaderboardEntryResponse]


# Session Schemas
class SessionCreate(BaseModel):
    """Schema for creating a session."""
    data: dict
    ttl_seconds: int = 3600  # Default 1 hour


class SessionResponse(BaseModel):
    """Schema for session response."""
    session_id: str
    data: dict
    expires_at: datetime
    created_at: datetime


# Pub/Sub Schemas
class PubSubPublish(BaseModel):
    """Schema for publishing a message."""
    channel: str
    payload: dict


class PubSubMessageResponse(BaseModel):
    """Schema for pub/sub message response."""
    channel: str
    payload: dict
    created_at: datetime


# Common Schemas
class HealthResponse(BaseModel):
    """Schema for health check response."""
    status: str
    database: str


class MessageResponse(BaseModel):
    """Schema for generic message response."""
    message: str
