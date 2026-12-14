"""Convenience launcher for the src/closer package."""

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
SOURCE_DIR = PROJECT_ROOT / "src"
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

from closer.main import main


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        raise SystemExit(f"Configuration error: {error}") from error
