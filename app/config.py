from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    data_dir: Path = Path("data")
    database_url: str = "sqlite:///data/docqa.db"
    model_config = SettingsConfigDict(env_file=".env")
settings = Settings()