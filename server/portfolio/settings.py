from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PORTFOLIO_")

    data_dir: Path = Path("/data")
    web_dist: Path = REPO_ROOT / "web" / "dist"
    contact_email: str = "contact@example.invalid"
    secret_key: SecretStr | None = None
    totp_key: SecretStr | None = None
    public_origin: str | None = None

    @property
    def database_path(self) -> Path:
        return self.data_dir / "app.db"

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.database_path}"

    @property
    def media_dir(self) -> Path:
        return self.data_dir / "media"

    @property
    def backups_dir(self) -> Path:
        return self.data_dir / "backups"
