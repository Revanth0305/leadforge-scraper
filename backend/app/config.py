from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "LeadForge Scraper"
    app_env: str = "development"
    database_path: str = "./data/leadforge.db"
    static_dir: str = ""
    auth_secret: str = ""
    google_places_api_key: str = ""
    google_cse_api_key: str = ""
    google_cse_cx: str = ""
    serpapi_key: str = ""
    serper_api_key: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def resolved_db_path(self) -> Path:
        path = Path(self.database_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path


settings = Settings()
