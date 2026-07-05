"""Environment-based Streamlit dashboard configuration."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True, slots=True)
class DashboardSettings:
    """Connection and request settings for the FastAPI backend."""

    api_base_url: str = os.getenv("FASTAPI_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    api_timeout_seconds: float = float(os.getenv("API_TIMEOUT_SECONDS", "10"))


settings = DashboardSettings()
