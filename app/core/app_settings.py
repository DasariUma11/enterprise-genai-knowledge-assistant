"""Application configuration loaded from environment variables."""

from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Enterprise GenAI Knowledge Assistant"
    log_level: str = "INFO"
    api_base_url: str = "http://localhost:8000"
    weather_city: str = "London"
    openweather_api_key: str = ""

    google_api_key: str = ""

    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k_results: int = 5

    max_file_size_mb: int = 10
    allowed_extensions: str = "pdf,txt,csv,xlsx,xls"

    embedding_model: str = "models/gemini-embedding-001"
    llm_model: str = "gemini-2.5-flash"

    # ChromaDB — disable vendor telemetry in dev and prod (safe default)
    anonymized_telemetry: bool = False

    base_dir: Path = Path(__file__).resolve().parents[2]
    data_dir: Path = base_dir / "data"
    upload_dir: Path = data_dir / "uploads"
    chroma_dir: Path = data_dir / "chroma_db"
    log_dir: Path = base_dir / "logs"

    @property
    def allowed_extension_list(self) -> List[str]:
        return [ext.strip().lower() for ext in self.allowed_extensions.split(",")]

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def api_key_configured(self) -> bool:
        key = self.google_api_key.strip()
        return bool(key) and key != "your_google_api_key_here"

    @property
    def openweather_api_key_configured(self) -> bool:
        key = self.openweather_api_key.strip()
        return bool(key) and key != "your_openweather_api_key_here"


settings = AppSettings()

# Ensure runtime directories exist
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.upload_dir.mkdir(parents=True, exist_ok=True)
settings.chroma_dir.mkdir(parents=True, exist_ok=True)
settings.log_dir.mkdir(parents=True, exist_ok=True)
