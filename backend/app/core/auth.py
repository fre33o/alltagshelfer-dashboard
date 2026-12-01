"""Login, sessions and permissions.

- Passwords are stored as scrypt hashes in config.yaml (create one with: python -m app.hash_password).
- The session is a signed cookie (itsdangerous), valid for SESSION_DAYS days.
- Failed logins are rate limited per client IP.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import time
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from pydantic import BaseModel

from .config import Person

COOKIE = "ah_session"
SESSION_DAYS = 90
_MAX_FAILS = 5
_FAIL_WINDOW = 600  # seconds


# ---------- password hashing (stdlib scrypt, no extra dependency) ----------

def hash_password(password: str, *, n: int = 2**14, r: int = 8, p: int = 1) -> str:
    salt = os.urandom(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, dklen=32)
    b = lambda x: base64.b64encode(x).decode()  # noqa: E731
    return f"scrypt${n}${r}${p}${b(salt)}${b(dk)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, n, r, p, salt, dk = stored.split("$")
        if algo != "scrypt":
            return False
        calc = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt),
                              n=int(n), r=int(r), p=int(p), dklen=len(base64.b64decode(dk)))
        return hmac.compare_digest(calc, base64.b64decode(dk))
    except (ValueError, TypeError):
        return False


# ---------- sessions ----------

def _serializer(request: Request) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(request.app.state.session_secret, salt="session")


def current_person(request: Request) -> Person:
    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(401, "not_logged_in")
    try:
        pid = _serializer(request).loads(token, max_age=SESSION_DAYS * 86400)
    except (BadSignature, SignatureExpired):
        raise HTTPException(401, "not_logged_in")
    person = request.app.state.config.person(pid)
    if not person:
        raise HTTPException(401, "not_logged_in")
    return person


def require_admin(person: Person = Depends(current_person)) -> Person:
    if person.role != "admin":
        raise HTTPException(403, "admin_only")
    return person


def require_module(module_id: str):
    """Dependency factory: person must be logged in and allowed to use module_id."""

    def dep(person: Person = Depends(current_person)) -> Person:
        if not person.may_use(module_id):
            raise HTTPException(403, "module_not_allowed")
        return person

    return dep


# ---------- routes ----------

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    user: str
    password: str


def _client_ip(request: Request) -> str:
    # X-Real-IP is only trusted behind our own proxy (docker-compose sets TRUST_PROXY=true for Caddy)
    if request.app.state.trust_proxy and request.headers.get("x-real-ip"):
        return request.headers["x-real-ip"]
    return request.client.host if request.client else "?"


def _secure(request: Request) -> bool:
    """COOKIE_SECURE=true/false forces it; "auto" (default) = Secure only when the request came via https."""
    mode = request.app.state.cookie_secure
    if mode in (True, False):
        return mode
    proto = request.headers.get("x-forwarded-proto", "") if request.app.state.trust_proxy else ""
    return request.url.scheme == "https" or proto == "https"


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response):
    ip = _client_ip(request)
    _fails = request.app.state.__dict__.setdefault("login_fails", defaultdict(list))
    now = time.time()
    if len(_fails) > 1000:  # forget old entries so the dict cannot grow without limit
        for k in [k for k, v in _fails.items() if not v or now - v[-1] > _FAIL_WINDOW]:
            del _fails[k]
    _fails[ip] = [t for t in _fails[ip] if now - t < _FAIL_WINDOW]
    if len(_fails[ip]) >= _MAX_FAILS:
        raise HTTPException(429, "too_many_attempts")
    person = request.app.state.config.person(body.user.strip().lower())
    # always run a hash check so timing does not reveal valid user names
    ok = verify_password(body.password, person.password_hash if person else hash_password(secrets.token_hex(8)))
    if not (person and ok):
        _fails[ip].append(now)
        raise HTTPException(401, "wrong_login")
    _fails.pop(ip, None)
    response.set_cookie(
        COOKIE, _serializer(request).dumps(person.id), max_age=SESSION_DAYS * 86400,
        httponly=True, samesite="lax", secure=_secure(request), path="/")
    return {"ok": True}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}
