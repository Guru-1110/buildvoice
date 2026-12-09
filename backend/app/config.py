from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")
    database_url: SecretStr = SecretStr("sqlite:///./buildvoice.db")
    frontend_origin: str = "http://localhost:5173"
    render: bool = False
    gnani_api_key: SecretStr = SecretStr("")
    gnani_mode: Literal["live", "replay"] = "live"
    speech_call_limit: int = Field(default=0, ge=0)
    cache_dir: Path = Path(".cache/tts")
    fixture_dir: Path = Path(__file__).resolve().parents[1] / "eval" / "fixtures"


settings = Settings()
