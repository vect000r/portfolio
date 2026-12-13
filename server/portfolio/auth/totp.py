import hmac
import secrets

import pyotp

from portfolio.auth.passwords import hasher, verify_hash

ISSUER = "Portfolio admin"
STEP_SECONDS = 30
TOLERANCE_STEPS = 1
RECOVERY_CODE_COUNT = 10


def new_secret() -> str:
    return pyotp.random_base32()


def provisioning_uri(secret: str, username: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name=ISSUER)


def matching_counter(secret: str, code: str, now: float, last_counter: int) -> int | None:
    totp = pyotp.TOTP(secret, interval=STEP_SECONDS)
    current = int(now // STEP_SECONDS)
    for counter in range(current - TOLERANCE_STEPS, current + TOLERANCE_STEPS + 1):
        expected = totp.generate_otp(counter)
        if counter > last_counter and hmac.compare_digest(expected.encode(), code.encode()):
            return counter
    return None


def new_recovery_codes() -> list[str]:
    return [secrets.token_hex(10) for _ in range(RECOVERY_CODE_COUNT)]


def hash_recovery_codes(codes: list[str]) -> list[str]:
    return [hasher.hash(code) for code in codes]


def remaining_after_recovery(hashes: list[str], code: str) -> list[str] | None:
    for index, stored in enumerate(hashes):
        if verify_hash(stored, code):
            return hashes[:index] + hashes[index + 1 :]
    return None
