from fastapi import Request

UNKNOWN = "unknown"


def client_address(request: Request) -> str:
    if request.app.state.settings.trust_fly_headers:
        forwarded = request.headers.get("fly-client-ip")
        if forwarded:
            return forwarded
    return request.client.host if request.client else UNKNOWN
