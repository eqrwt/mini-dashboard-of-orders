from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    steps = [
        [sys.executable, str(ROOT / "scripts/verify_env.py")],
        [sys.executable, str(ROOT / "scripts/check_supabase_table.py")],
        [sys.executable, str(ROOT / "scripts/upload_to_retailcrm.py")],
        [sys.executable, str(ROOT / "scripts/sync_retailcrm_to_supabase.py")],
    ]
    for cmd in steps:
        result = subprocess.run(cmd, cwd=ROOT, check=False)
        if result.returncode != 0:
            sys.exit(result.returncode)
    print("Pipeline finished: verify, upload, sync.")


if __name__ == "__main__":
    main()
