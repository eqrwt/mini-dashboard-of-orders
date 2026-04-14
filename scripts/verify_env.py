from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    env_path = ROOT / ".env"
    if not env_path.exists():
        print(f"ERROR: {env_path} not found.")
        print("Copy .env.example to .env and fill in your credentials.")
        return 1

    load_dotenv(env_path)

    required = [
        "RETAILCRM_BASE_URL",
        "RETAILCRM_API_KEY",
        "SUPABASE_URL",
        "SUPABASE_SERVICE_ROLE_KEY",
        "TELEGRAM_BOT_TOKEN",
        "TELEGRAM_CHAT_ID",
    ]
    missing = [key for key in required if not os.getenv(key, "").strip()]
    if missing:
        print("ERROR: Missing or empty variables:", ", ".join(missing))
        return 1

    if not os.getenv("RETAILCRM_SITE", "").strip():
        print("NOTE: RETAILCRM_SITE not set; scripts default site code to 'store'.")
    print("OK: Required environment variables are present.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
