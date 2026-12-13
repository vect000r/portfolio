from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PORTFOLIO_")

    data_dir: Path = Path("/data")
    web_dist: Path = REPO_ROOT / "web" / "dist"
    contact_email: str = "contact@example.invalid"

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.data_dir / 'app.db'}"
