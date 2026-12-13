import base64
import hashlib
import hmac
import secrets

from cryptography.fernet import Fernet, InvalidToken
from pydantic import SecretStr

from portfolio.settings import Settings

MIN_KEY_LENGTH = 32


class AdminNotConfigured(Exception):
    pass


def require_keys(settings: Settings) -> None:
    _key(settings.secret_key)
    _key(settings.totp_key)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def keyed_hash(settings: Settings, value: str) -> str:
    return hmac.new(_key(settings.secret_key), value.encode(), hashlib.sha256).hexdigest()


def encrypt_totp_secret(settings: Settings, secret: str) -> str:
    return _fernet(settings).encrypt(secret.encode()).decode()


def decrypt_totp_secret(settings: Settings, encrypted: str) -> str:
    try:
        return _fernet(settings).decrypt(encrypted.encode()).decode()
    except InvalidToken as error:
        raise AdminNotConfigured("PORTFOLIO_TOTP_KEY does not match the stored secret") from error


def _fernet(settings: Settings) -> Fernet:
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(_key(settings.totp_key)).digest()))


def _key(value: SecretStr | None) -> bytes:
    if value is None or len(value.get_secret_value()) < MIN_KEY_LENGTH:
        raise AdminNotConfigured(
            f"PORTFOLIO_SECRET_KEY and PORTFOLIO_TOTP_KEY need {MIN_KEY_LENGTH}+ characters"
        )
    return value.get_secret_value().encode()
