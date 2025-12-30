import asyncio
import json
from typing import AsyncGenerator, Set
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.database import get_async_session, async_session_maker
from app.schemas import PubSubPublish, MessageResponse
from app.services.pubsub_service import PubSubService

router = APIRouter(prefix="/api/pubsub", tags=["Pub/Sub"])

# Track active WebSocket connections per channel
active_connections: dict[str, Set[WebSocket]] = {}


@router.post("/publish", response_model=MessageResponse)
async def publish_message(
    data: PubSubPublish,
):
    """Publish a message to a channel using PostgreSQL NOTIFY."""
    async with async_session_maker() as session:
        await session.begin()
        async with session.connection() as conn:
            await PubSubService.publish(conn, data.channel, data.payload)

            # Also send to active WebSocket connections
            if data.channel in active_connections:
                message = json.dumps({"channel": data.channel, "payload": data.payload})
                for ws in list(active_connections[data.channel]):
                    try:
                        await ws.send_text(message)
                    except Exception:
                        active_connections[data.channel].discard(ws)

            return MessageResponse(message=f"Message published to channel '{data.channel}'")


@router.websocket("/{channel}")
async def websocket_subscribe(websocket: WebSocket, channel: str):
    """
    Subscribe to a channel via WebSocket.
    Receives real-time notifications using PostgreSQL LISTEN.
    """
    await websocket.accept()

    # Add connection to active connections
    if channel not in active_connections:
        active_connections[channel] = set()
    active_connections[channel].add(websocket)

    listener_task = None

    try:
        # Start PostgreSQL listener
        listener_task = asyncio.create_task(
            pg_listener(websocket, channel)
        )

        # Keep connection alive and handle client messages
        while True:
            try:
                # Wait for client message (ping/pong)
                await websocket.receive_text()
            except WebSocketDisconnect:
                break

    except Exception as e:
        print(f"WebSocket error: {e}")

    finally:
        # Cleanup
        if listener_task:
            listener_task.cancel()
        active_connections[channel].discard(websocket)
        if not active_connections[channel]:
            del active_connections[channel]
        await websocket.close()


async def pg_listener(websocket: WebSocket, channel: str):
    """PostgreSQL LISTEN task for receiving notifications."""
    async with async_session_maker() as session:
        async with session.connection() as conn:
            # Start listening to the channel
            await conn.execute(text(f"LISTEN {channel}"))
            await conn.commit()

            # Poll for notifications
            while True:
                try:
                    # Check for NOTIFY messages
                    result = await conn.execute(text("SELECT 1"))
                    await conn.commit()

                    # Get notifications from asyncpg
                    if hasattr(conn.connection.connection, 'notifies'):
                        while conn.connection.connection.notifies:
                            notify = conn.connection.connection.notifies.pop(0)
                            message = {
                                "channel": notify.channel,
                                "payload": json.loads(notify.payload),
                            }
                            await websocket.send_json(message)

                    await asyncio.sleep(0.1)

                except Exception:
                    break
