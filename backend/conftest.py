from __future__ import annotations

import sys
from pathlib import Path

# Ensure the backend parent directory is on sys.path so that
# `from app.main import app` works when running pytest from backend/.
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR.parent) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR.parent))
