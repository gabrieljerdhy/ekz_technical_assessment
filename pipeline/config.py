from __future__ import annotations

import os
from decimal import Decimal, getcontext

from dotenv import load_dotenv

# High precision for money math
getcontext().prec = 28

# Load API key from the provided local API .env if present
# Prefer an environment-level API_KEY override
load_dotenv(os.path.join("api", ".env"))

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api/v1")
API_KEY = os.getenv("API_KEY", "")

DEFAULT_TARGET_MARGIN = Decimal("0.12")

# SQLite DB URL (file in project root)
DB_URL = os.getenv("DB_URL", "sqlite:///repricing.db")


# Headers for the provided local API
def auth_headers() -> dict[str, str]:
    if not API_KEY:
        return {}
    return {"X-API-Key": API_KEY}
