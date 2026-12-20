"""Remote authentication must fail closed and accept only the configured Firebase owner."""
from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from backend.config import settings
from backend.security import auth


def _request(host: str = "203.0.113.10") -> Request:
    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
        "method": "GET", "scheme": "https", "path": "/api/test",
        "raw_path": b"/api/test", "query_string": b"", "headers": [],
        "client": (host, 12345), "server": ("sentinel.example", 443),
    }
    return Request(scope)


def test_remote_without_credentials_is_rejected(monkeypatch):
    monkeypatch.setattr(settings, "require_auth", True)
    monkeypatch.setattr(settings, "api_token", "local-secret-token")
    monkeypatch.setattr(auth, "_verify_firebase_token", lambda token: None)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(auth.verify_api_auth(_request(), authorization=None, x_sentinel_token=None))
    assert exc.value.status_code == 401


def test_remote_invalid_firebase_token_is_rejected(monkeypatch):
    monkeypatch.setattr(settings, "require_auth", True)
    monkeypatch.setattr(settings, "api_token", "local-secret-token")
    monkeypatch.setattr(auth, "_verify_firebase_token", lambda token: None)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(auth.verify_api_auth(_request(), authorization="Bearer forged-token", x_sentinel_token=None))
    assert exc.value.status_code == 401


def test_remote_allowlisted_firebase_user_is_accepted(monkeypatch):
    monkeypatch.setattr(settings, "require_auth", True)
    monkeypatch.setattr(settings, "api_token", "local-secret-token")
    monkeypatch.setattr(auth, "_verify_firebase_token", lambda token: "owner-uid" if token == "signed-token" else None)
    req = _request()
    result = asyncio.run(auth.verify_api_auth(req, authorization="Bearer signed-token", x_sentinel_token=None))
    assert result is True
    assert req.state.auth_mode == "firebase"
    assert req.state.user_id == "owner-uid"


def test_multiple_firebase_uids_are_rejected_by_verifier(monkeypatch):
    monkeypatch.setattr(settings, "firebase_allowed_uids", ["owner-a", "owner-b"])
    monkeypatch.setattr(auth, "_firebase_admin_app", lambda: object())
    assert auth._verify_firebase_token("anything") is None
