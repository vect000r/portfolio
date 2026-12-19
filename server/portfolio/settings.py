from pathlib import Path
from urllib.parse import urlsplit

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PORTFOLIO_")

    data_dir: Path = Path("/data")
    web_dist: Path = REPO_ROOT / "web" / "dist"
    contact_email: str = "contact@example.invalid"
    secret_key: SecretStr | None = None
    totp_key: SecretStr | None = None
    public_origin: str = "http://localhost:8000"
    trust_fly_headers: bool = False

    @field_validator("public_origin")
    @classmethod
    def _valid_origin(cls, value: str) -> str:
        parts = urlsplit(value.strip())
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError("public_origin must be an http(s) origin such as https://example.com")
        if parts.path not in ("", "/") or parts.query or parts.fragment or parts.username:
            raise ValueError("public_origin must not contain a path, query or credentials")
        return f"{parts.scheme}://{parts.netloc}"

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
