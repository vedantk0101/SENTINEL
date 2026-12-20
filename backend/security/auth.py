"""Authentication and secret-redaction helpers."""

from __future__ import annotations

import hmac
import json
import re
from functools import lru_cache
from typing import Any

from fastapi import Header, HTTPException, Request, status

from backend.config import settings

_SECRET_PATTERNS = [
    re.compile(r"(sk-[A-Za-z0-9_\-]{12,})"),
    re.compile(r"(Bearer\s+)[A-Za-z0-9_\-\.]{16,}", re.IGNORECASE),
    re.compile(r"((?:api[_-]?key|token|password|secret)\s*[=:]\s*['\"]?)([^'\"\s,;]{8,})", re.IGNORECASE),
]


def redact_secrets(text: str) -> str:
    """Mask API keys, bearer tokens, and passwords in logs or error messages."""
    if not text:
        return text
    out = str(text)
    if settings.groq_api_key and len(settings.groq_api_key) >= 6:
        out = out.replace(settings.groq_api_key, "[REDACTED_GROQ_KEY]")
    if settings.api_token and len(settings.api_token) >= 6:
        out = out.replace(settings.api_token, "[REDACTED_API_TOKEN]")
    if settings.companion_token and len(settings.companion_token) >= 6:
        out = out.replace(settings.companion_token, "[REDACTED_COMPANION_TOKEN]")
    out = _SECRET_PATTERNS[0].sub("[REDACTED_KEY]", out)
    out = _SECRET_PATTERNS[1].sub(r"\1[REDACTED_TOKEN]", out)
    out = _SECRET_PATTERNS[2].sub(r"\1[REDACTED]", out)
    return out


def redact_obj(obj: Any) -> Any:
    if isinstance(obj, str):
        return redact_secrets(obj)
    if isinstance(obj, dict):
        sanitized = {}
        for k, v in obj.items():
            if str(k).lower() in {"api_key", "groq_api_key", "authorization", "token", "password", "secret"}:
                sanitized[k] = "[REDACTED]"
            else:
                sanitized[k] = redact_obj(v)
        return sanitized
    if isinstance(obj, list):
        return [redact_obj(x) for x in obj]
    return obj


@lru_cache(maxsize=1)
def _firebase_admin_app():
    """Create Firebase Admin app lazily; never accept an unverified client identity."""
    if not settings.firebase_service_account_json or not settings.firebase_project_id:
        return None
    try:
        import firebase_admin
        from firebase_admin import credentials
        try:
            return firebase_admin.get_app("sentinel-auth")
        except ValueError:
            service_account = json.loads(settings.firebase_service_account_json)
            cred = credentials.Certificate(service_account)
            return firebase_admin.initialize_app(
                cred, {"projectId": settings.firebase_project_id}, name="sentinel-auth"
            )
    except Exception as exc:
        raise RuntimeError("Firebase Admin authentication is misconfigured.") from exc


def _verify_firebase_token(token: str) -> str | None:
    # Fail closed unless a service account AND a single owner UID are configured.
    if len(settings.firebase_allowed_uids) != 1:
        return None
    try:
        app = _firebase_admin_app()
        if app is None:
            return None
        from firebase_admin import auth as firebase_auth
        decoded = firebase_auth.verify_id_token(token, app=app, check_revoked=True)
        uid = str(decoded.get("uid", ""))
        if not uid or uid not in settings.firebase_allowed_uids:
            return None
        return uid
    except Exception:
        return None


async def verify_api_auth(
    request: Request,
    authorization: str | None = Header(default=None),
    x_sentinel_token: str | None = Header(default=None),
) -> bool:
    """Authenticate local installs with the device token and remote users with Firebase.

    Remote access is fail-closed: Firebase Admin credentials and an explicit UID
    allowlist are required. The allowlist is intentionally owner-only because this
    application controls one Windows machine and its local data, not a multi-tenant cloud.
    """
    client_host = request.client.host if request.client else ""
    is_local = client_host in {"127.0.0.1", "::1", "localhost", "testclient"}

    # Prefer the dedicated local-device token when present.
    if x_sentinel_token and hmac.compare_digest(x_sentinel_token, settings.api_token):
        request.state.auth_mode = "local_token"
        request.state.user_id = "local-owner"
        return True

    bearer = ""
    if authorization and authorization.lower().startswith("bearer "):
        bearer = authorization[7:].strip()
        if bearer and hmac.compare_digest(bearer, settings.api_token):
            request.state.auth_mode = "local_token"
            request.state.user_id = "local-owner"
            return True
        uid = _verify_firebase_token(bearer) if bearer else None
        if uid:
            request.state.auth_mode = "firebase"
            request.state.user_id = uid
            return True

    # Development convenience is loopback-only. It never grants remote access.
    if not settings.require_auth and is_local:
        request.state.auth_mode = "loopback_development"
        request.state.user_id = "local-owner"
        return True

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required. Use the local SENTINEL device token or an allowlisted Firebase ID token.",
    )
