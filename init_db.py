"""
Initialize script to create database and tables.
Run this before starting the application.
"""
import asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

# Connect to postgres database to create new database
ADMIN_DB_URL = "postgresql+asyncpg://admin:uWzT4zY64T9aQJ@127.0.0.1:5414/postgres"
DB_URL = "postgresql+asyncpg://admin:uWzT4zY64T9aQJ@127.0.0.1:5414/postgresql_study"


async def create_database():
    """Create the database if it doesn't exist."""
    # Connect to postgres database to create new database
    engine = create_async_engine(ADMIN_DB_URL, isolation_level="AUTOCOMMIT")

    try:
        async with engine.connect() as conn:
            # Check if database exists
            result = await conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = 'postgresql_study'")
            )
            exists = result.scalar_one_or_none()

            if not exists:
                await conn.execute(text("CREATE DATABASE postgresql_study"))
                print("Database 'postgresql_study' created successfully!")
            else:
                print("Database 'postgresql_study' already exists.")
    finally:
        await engine.dispose()


async def create_tables():
    """Create all tables using SQLAlchemy models."""
    from app.database import engine
    from app.models import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Tables created successfully!")


async def main():
    """Main initialization function."""
    print("Initializing PostgreSQL database...")
    await create_database()
    await create_tables()
    print("Initialization complete!")


if __name__ == "__main__":
    asyncio.run(main())
