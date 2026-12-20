from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]
_DEV_EPHEMERAL_SECRET = secrets.token_urlsafe(48)


def _resolve_jwt_secret() -> str:
    env = os.getenv("ENV", "development").lower()
    secret = os.getenv("JWT_SECRET_KEY", "").strip()
    if secret:
        if len(secret) < 32:
            logger.warning("JWT_SECRET_KEY 32 karakterden kisa; guclu bir anahtar onerilir.")
        return secret
    if env == "production":
        raise RuntimeError("Production ortaminda JWT_SECRET_KEY environment variable zorunludur.")
    logger.warning("JWT_SECRET_KEY tanimli degil; gelistirme icin gecici process anahtari uretildi.")
    return _DEV_EPHEMERAL_SECRET


def _resolve_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "").strip()
    if raw:
        return [origin.strip() for origin in raw.split(",") if origin.strip()]
    return [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://localhost:8001",
        "http://localhost:8002",
        "http://127.0.0.1:8002",
        "http://localhost:8003",
        "http://127.0.0.1:8003",
    ]


@dataclass(frozen=True)
class Settings:
    """Merkezi uygulama ayarlari."""

    ENV: str = os.getenv("ENV", "development").lower()
    BASE_DIR: Path = BASE_DIR
    LEGACY_ASSETS_DIR: Path = BASE_DIR.parent.parent / "kurslar"
    FRONTEND_DIST_DIR: Path = BASE_DIR.parent / "frontend" / "dist"
    DB_PATH: str = os.getenv("ENGLISHBUS_DB_PATH", str(BASE_DIR / "englishbus_v3.db"))
    TTS_CACHE_DIR: Path = Path(os.getenv("TTS_CACHE_DIR", str(BASE_DIR / "cache" / "tts")))
    JWT_SECRET_KEY: str = field(default_factory=_resolve_jwt_secret)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    CORS_ORIGINS: list[str] = field(default_factory=_resolve_cors_origins)
    MAX_ITEMS_PER_SESSION: int = 40


settings = Settings()
