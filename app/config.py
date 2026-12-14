from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./arbiter-lite.db"
    router_backend: Literal["rules", "laya"] = "rules"
    laya_url: str = "http://host.docker.internal:8010"
    laya_timeout: float = Field(default=2.0, gt=0)
    app_version: str = "0.1.0"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"


def get_settings() -> Settings:
    return Settings()
