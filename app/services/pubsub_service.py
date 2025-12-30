import json
from typing import Any
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.models import PubSubMessage


class PubSubService:
    """Service for PostgreSQL Pub/Sub using LISTEN/NOTIFY."""

    @staticmethod
    async def publish(
        conn: AsyncConnection, channel: str, payload: dict[str, Any]
    ) -> None:
        """
        Publish a message to a channel using PostgreSQL NOTIFY.
        Message is also stored in pubsub_messages table for history.
        """
        # Store message in database for history
        await conn.execute(
            text("""
                INSERT INTO pubsub_messages (channel, payload)
                VALUES (:channel, :payload::jsonb)
            """),
            {"channel": channel, "payload": json.dumps(payload)}
        )

        # Send notification via PostgreSQL NOTIFY
        payload_json = json.dumps(payload)
        await conn.execute(
            text(f"NOTIFY {channel}, '{payload_json.replace("'", "''")}'")
        )
        await conn.commit()

    @staticmethod
    async def get_recent_messages(
        conn: AsyncConnection, channel: str, limit: int = 100
    ) -> list[dict[str, Any]]:
        """Get recent messages from a channel."""
        result = await conn.execute(
            text("""
                SELECT id, channel, payload, created_at
                FROM pubsub_messages
                WHERE channel = :channel
                ORDER BY created_at DESC
                LIMIT :limit
            """),
            {"channel": channel, "limit": limit}
        )
        rows = result.fetchall()
        return [
            {
                "id": row.id,
                "channel": row.channel,
                "payload": row.payload,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ]
