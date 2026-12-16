from pathlib import Path
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    data_dir: Path = Path("data")
    database_url: str = "sqlite:///data/docqa.db"
    max_upload_mb: int = 20
    chunk_size: int = 200      # words per chunk
    chunk_overlap: int = 40    # words shared between neighbouring chunks
    model_config = SettingsConfigDict(env_file=".env")
    @model_validator(mode="after")
    def check_chunk_settings(self):
        if not 0 <= self.chunk_overlap < self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")
        return self
    @property
    def upload_dir(self) -> Path:
        return self.data_dir / "uploads"
settings = Settings()