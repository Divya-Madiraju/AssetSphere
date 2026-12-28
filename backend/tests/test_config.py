"""Unit tests for core application settings and database engine setup."""

from sqlalchemy import text

from app.core.config import Settings
from app.core.database import build_engine


def test_settings_cors_parsing_comma_separated() -> None:
    """Comma-separated CORS origins parse cleanly into a list."""
    settings = Settings(CORS_ORIGINS="http://localhost:5173, https://app.example.com")
    assert settings.CORS_ORIGINS == ["http://localhost:5173", "https://app.example.com"]


def test_settings_upload_limits() -> None:
    """Upload byte limit and resolved upload path compute properly."""
    settings = Settings(MAX_UPLOAD_SIZE_MB=20, UPLOAD_DIR="./uploads")
    assert settings.max_upload_bytes == 20 * 1024 * 1024
    assert settings.upload_path.name == "uploads"


def test_sqlite_engine_enforces_foreign_keys() -> None:
    """SQLite connections automatically enable PRAGMA foreign_keys=ON."""
    db_engine = build_engine("sqlite:///:memory:")
    with db_engine.connect() as conn:
        result = conn.execute(text("PRAGMA foreign_keys")).scalar()
        assert result == 1
    db_engine.dispose()
