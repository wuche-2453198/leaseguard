from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).with_name(".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str
    app_secret: str
    environment: str = "development"
    app_origin: str = "http://127.0.0.1:5173"
    session_cookie: str = "leaseguard_session"
    storage_root: str = str(Path(__file__).with_name(".data"))
    ocr_max_side_len: int = 960
    ocr_det_limit_side_len: int = 960
    ocr_threads: int = 1

    @property
    def is_development(self) -> bool:
        return self.environment.lower() in {"development", "test"}


settings = Settings()
