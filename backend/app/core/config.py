from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from pathlib import Path


class Settings(BaseSettings):
    app_name: str = "Excel Pivot Studio"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8011
    app_debug: bool = True
    frontend_origin: str = "http://localhost:5173"

    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = ""
    db_name: str = "excel_pivot_studio"

    storage_dir: str = "storage"
    upload_max_mb: int = 20
    session_ttl_hours: int = 24

    secret_key: str = "change-this-in-production"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def database_url(self) -> str:
        pwd = f":{self.db_password}" if self.db_password else ""
        return f"mysql+pymysql://{self.db_user}{pwd}@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"

    @property
    def base_dir(self) -> Path:
        return Path(__file__).resolve().parents[2]

    @property
    def storage_path(self) -> Path:
        p = self.base_dir / self.storage_dir
        p.mkdir(parents=True, exist_ok=True)
        (p / "uploads").mkdir(parents=True, exist_ok=True)
        (p / "exports").mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
