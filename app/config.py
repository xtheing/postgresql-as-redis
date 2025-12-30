from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    database_url: str = "postgresql+asyncpg://admin:uWzT4zY64T9aQJ@127.0.0.1:5414/postgresql_study"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
