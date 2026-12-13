from fastapi import FastAPI, Request

PRIVATE_PREFIXES = ("/admin", "/api/admin")


def mark_admin_responses_private(app: FastAPI) -> None:
    @app.middleware("http")
    async def private_admin(request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        if any(path == prefix or path.startswith(f"{prefix}/") for prefix in PRIVATE_PREFIXES):
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Robots-Tag"] = "noindex"
        return response
