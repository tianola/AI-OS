"""Optional API bearer-token auth (M10-11).

When settings.api_key is set, requests must carry `Authorization: Bearer <key>`
or `X-API-Key: <key>`; otherwise the API stays open for local dev.
"""

from __future__ import annotations

import hmac

from fastapi import HTTPException, Request

from app.config.settings import settings


def _token_ok(token: str) -> bool:
    if not settings.api_key:
        return True
    return hmac.compare_digest(token, settings.api_key)


async def require_api_key(request: Request) -> None:
    if not settings.api_key:
        return
    if request.url.path.startswith(("/health", "/metrics")):
        return  # operational probes stay open
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth[7:].strip()
    else:
        token = request.headers.get("X-API-Key", "")
    if not token or not _token_ok(token):
        raise HTTPException(status_code=401, detail="invalid or missing API key")
