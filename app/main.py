import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import engine, async_session_maker
from app.models import Base
from app.services.cache_service import CacheService
from app.routers import cache, queue, leaderboard, session, pubsub
from app.schemas import HealthResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup: Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Start background task for cleaning expired cache entries
    cleanup_task = asyncio.create_task(cleanup_expired_cache())

    yield

    # Shutdown: Cleanup
    cleanup_task.cancel()
    await engine.dispose()


app = FastAPI(
    title="PostgreSQL as Redis",
    description="A PostgreSQL-based alternative to Redis using FastAPI and SQLAlchemy",
    version="1.0.0",
    lifespan=lifespan,
)


async def cleanup_expired_cache():
    """Background task to clean expired cache entries every minute."""
    while True:
        try:
            await asyncio.sleep(60)
            async with async_session_maker() as session:
                count = await CacheService.clean_expired(session)
                if count > 0:
                    print(f"Cleaned {count} expired cache entries")
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"Error cleaning expired cache: {e}")


# Include routers
app.include_router(cache.router)
app.include_router(queue.router)
app.include_router(leaderboard.router)
app.include_router(session.router)
app.include_router(pubsub.router)


@app.get("/", response_model=dict)
async def root():
    """Root endpoint."""
    return {
        "message": "PostgreSQL as Redis - A FastAPI + SQLAlchemy implementation",
        "docs": "/docs",
        "endpoints": {
            "cache": "/api/cache",
            "queue": "/api/queue",
            "leaderboard": "/api/leaderboard",
            "session": "/api/session",
            "pubsub": "/api/pubsub",
        },
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    try:
        from sqlalchemy import text
        async with async_session_maker() as session:
            await session.execute(text("SELECT 1"))
        return HealthResponse(status="healthy", database="connected")
    except Exception as e:
        return HealthResponse(status="unhealthy", database=f"error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
