from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    env_path = None
    for name in (".env", ".env.example"):
        candidate = ROOT / name
        if candidate.exists():
            env_path = candidate
            break
    if env_path is None:
        print("ERROR: Neither .env nor .env.example found in the project root.")
        print("Create .env (see .env.example) or copy: cp .env.example .env")
        return 1

    load_dotenv(env_path)
    if env_path.name == ".env.example":
        print(
            "NOTE: Using .env.example. Prefer .env (gitignored) for real secrets; "
            "keep .env.example as non-secret placeholders if you push to GitHub."
        )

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
