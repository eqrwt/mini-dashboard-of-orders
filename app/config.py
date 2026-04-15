from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
for _env_name in (".env", ".env.example"):
    _env_path = PROJECT_ROOT / _env_name
    if _env_path.exists():
        load_dotenv(_env_path)
        break


def _require(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


@dataclass(frozen=True)
class RetailCRMSettings:
    base_url: str
    api_key: str
    site: str

    @classmethod
    def from_env(cls) -> "RetailCRMSettings":
        return cls(
            base_url=_require("RETAILCRM_BASE_URL").rstrip("/"),
            api_key=_require("RETAILCRM_API_KEY"),
            site=os.getenv("RETAILCRM_SITE", "store"),
        )


@dataclass(frozen=True)
class SupabaseSettings:
    url: str
    service_role_key: str

    @classmethod
    def from_env(cls) -> "SupabaseSettings":
        return cls(
            url=_require("SUPABASE_URL").rstrip("/"),
            service_role_key=_require("SUPABASE_SERVICE_ROLE_KEY"),
        )


@dataclass(frozen=True)
class TelegramSettings:
    bot_token: str
    chat_id: str
    alert_threshold: float

    @classmethod
    def from_env(cls) -> "TelegramSettings":
        return cls(
            bot_token=_require("TELEGRAM_BOT_TOKEN"),
            chat_id=_require("TELEGRAM_CHAT_ID"),
            alert_threshold=float(os.getenv("ALERT_THRESHOLD", "50000")),
        )
