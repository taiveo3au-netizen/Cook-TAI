"""
HTTP Basic Auth optional middleware.

- Chỉ bật khi cả AUTH_USERNAME và AUTH_PASSWORD đều có trong env.
- Khi bật: mọi request đều cần header Authorization: Basic ...
- Browser sẽ tự popup hỏi user/pass lần đầu, sau đó ghi nhớ.
- Khi tắt (local mode): không kiểm tra gì cả.
"""
from __future__ import annotations

import base64
import secrets

from fastapi import Request
from fastapi.responses import Response, JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .config import settings, auth_enabled


# Các path không bị chặn (để health check + manifest dùng public)
PUBLIC_PATHS = {"/api/health", "/manifest.json", "/sw.js"}
PUBLIC_PREFIXES = ("/icon-",)


def _challenge() -> Response:
    return Response(
        content="Authentication required",
        status_code=401,
        headers={"WWW-Authenticate": 'Basic realm="Bep Nha"'},
    )


class BasicAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not auth_enabled():
            return await call_next(request)

        path = request.url.path
        if path in PUBLIC_PATHS or any(path.startswith(p) for p in PUBLIC_PREFIXES):
            return await call_next(request)

        header = request.headers.get("authorization") or request.headers.get("Authorization")
        if not header or not header.lower().startswith("basic "):
            return _challenge()

        try:
            raw = base64.b64decode(header.split(" ", 1)[1]).decode("utf-8", errors="replace")
            user, _, pwd = raw.partition(":")
        except Exception:
            return _challenge()

        # So sánh constant-time để tránh timing attack
        ok_user = secrets.compare_digest(user, settings.AUTH_USERNAME or "")
        ok_pwd = secrets.compare_digest(pwd, settings.AUTH_PASSWORD or "")
        if not (ok_user and ok_pwd):
            return _challenge()

        return await call_next(request)
