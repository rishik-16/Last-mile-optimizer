from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    env: str = "development"
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    database_url: str = "postgresql+asyncpg://lmo:lmopass@postgres/lastmile"
    redis_url: str = "redis://redis:6379"

    jwt_secret: str = "change-me-in-production-use-openssl-rand-hex-32"
    jwt_algorithm: str = "HS256"
    # 30 days — no surprise logouts during demos
    access_token_expire_minutes: int = 43200

    num_agents: int = 500
    city: str = "Hyderabad, India"
    openweather_api_key: str = ""
    mapbox_token: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
