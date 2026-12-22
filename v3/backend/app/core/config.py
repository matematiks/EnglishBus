from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BASE_DIR.parent.parent
_DEV_EPHEMERAL_SECRET = secrets.token_urlsafe(48)


def _load_dotenv_if_present() -> None:
    """Proje koku ve backend dizinindeki .env dosyalarini python-dotenv olmadan yukler."""
    for env_path in (REPO_ROOT / ".env", BASE_DIR / ".env"):
        if not env_path.is_file():
            continue
        try:
            for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                if line.startswith("export "):
                    line = line[len("export ") :].strip()
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip()
                if (
                    len(value) >= 2
                    and value[0] == value[-1]
                    and value[0] in ("'", '"')
                ):
                    value = value[1:-1]
                if key:
                    os.environ.setdefault(key, value)
        except OSError as exc:
            logger.warning(".env dosyasi okunamadi (%s): %s", env_path, exc)


_load_dotenv_if_present()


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
    ELEVENLABS_API_KEY: str = os.getenv("ELEVENLABS_API_KEY", "").strip()
    ELEVENLABS_MODEL_ID: str = os.getenv("ELEVENLABS_MODEL_ID", "eleven_turbo_v2_5").strip()
    ELEVENLABS_VOICE_ID_EN: str = os.getenv(
        "ELEVENLABS_VOICE_ID_EN", "EXAVITQu4vr4xnSDxMaL"
    ).strip()
    ELEVENLABS_VOICE_ID_TR: str = os.getenv(
        "ELEVENLABS_VOICE_ID_TR", "EXAVITQu4vr4xnSDxMaL"
    ).strip()
    JWT_SECRET_KEY: str = field(default_factory=_resolve_jwt_secret)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    CORS_ORIGINS: list[str] = field(default_factory=_resolve_cors_origins)
    MAX_ITEMS_PER_SESSION: int = 40


settings = Settings()


def version_asset_url(url: Optional[str]) -> Optional[str]:
    """Yerel /assets/ dosyalarina mtime-boyut, dinamik TTS URL'lerine saglayici surumu ekler."""
    if not url:
        return None
    clean = url.strip()
    if not clean:
        return None

    if clean.startswith("/assets/"):
        path_only = clean.split("?", 1)[0]
        rel = path_only[len("/assets/"):]
        target = settings.LEGACY_ASSETS_DIR / rel
        try:
            st = target.stat()
        except OSError:
            return clean
        return f"{path_only}?v={int(st.st_mtime)}-{st.st_size}"

    if clean.startswith("/api/audio/tts"):
        if "v=" not in clean:
            sep = "&" if "?" in clean else "?"
            tag = (
                f"el-{settings.ELEVENLABS_MODEL_ID}"
                if settings.ELEVENLABS_API_KEY
                else "edge"
            )
            return f"{clean}{sep}v={tag}"
        return clean

    return clean
