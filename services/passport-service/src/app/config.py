import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env", override=False)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    PORT = int(os.getenv("PORT", "8003"))

    # JWT (for validating tokens from User Service)
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", "15"))
    )

    # External service URLs (via gateway)
    USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://host.docker.internal:8001")
    ACHIEVEMENT_SERVICE_URL = os.getenv("ACHIEVEMENT_SERVICE_URL", "http://host.docker.internal:8002")

    # HTTP client settings
    HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "2.0"))
    HTTP_MAX_RETRIES = int(os.getenv("HTTP_MAX_RETRIES", "2"))