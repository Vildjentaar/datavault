"""Centralized Microsoft Entra ID access-token validation and identity resolution."""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.request
from dataclasses import dataclass
from typing import Any

import jwt
from jwt import PyJWKClient
from jwt.exceptions import PyJWKClientConnectionError

from errors import ForbiddenError, ServiceUnavailableError, UnauthenticatedError

REQUIRED_SCOPE = "access_as_user"
DISCOVERY_CACHE_SECONDS = 3600
JWKS_CACHE_SECONDS = 300
CLOCK_LEEWAY_SECONDS = 60
MICROSOFT_LOGIN_HOST = "https://login.microsoftonline.com/"

_discovery_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_jwk_clients: dict[str, PyJWKClient] = {}
_cache_lock = threading.Lock()


@dataclass(frozen=True)
class Identity:
    owner_id: str

    def __post_init__(self) -> None:
        if not self.owner_id or "/" in self.owner_id or "\\" in self.owner_id:
            raise ValueError("Identity owner_id must be non-empty and contain no path separators.")


def _required_env(name: str) -> str:
    return os.environ.get(name, "").strip()


def _bearer_token(req: Any) -> str:
    headers = getattr(req, "headers", None) or {}
    raw = headers.get("Authorization") or headers.get("authorization") or ""
    scheme, _, token = raw.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise UnauthenticatedError()
    return token.strip()


def _discovery(tenant_id: str) -> dict[str, Any]:
    now = time.monotonic()
    with _cache_lock:
        cached = _discovery_cache.get(tenant_id)
    if cached is not None and now - cached[0] < DISCOVERY_CACHE_SECONDS:
        return cached[1]

    url = f"{MICROSOFT_LOGIN_HOST}{tenant_id}/v2.0/.well-known/openid-configuration"
    try:
        with urllib.request.urlopen(url, timeout=10) as response:  # noqa: S310 - fixed Microsoft host
            document = json.loads(response.read())
    except Exception as exc:
        raise ServiceUnavailableError() from exc

    issuer = document.get("issuer")
    jwks_uri = document.get("jwks_uri")
    if (
        not isinstance(issuer, str)
        or not issuer.startswith(MICROSOFT_LOGIN_HOST)
        or not issuer.endswith("/v2.0")
        or not isinstance(jwks_uri, str)
        or not jwks_uri.startswith(MICROSOFT_LOGIN_HOST)
    ):
        raise UnauthenticatedError()

    with _cache_lock:
        _discovery_cache[tenant_id] = (now, document)
    return document


def _jwk_client(jwks_uri: str) -> PyJWKClient:
    with _cache_lock:
        client = _jwk_clients.get(jwks_uri)
        if client is None:
            client = PyJWKClient(jwks_uri, cache_keys=True, lifespan=JWKS_CACHE_SECONDS)
            _jwk_clients[jwks_uri] = client
        return client


def resolve_identity(req: Any) -> Identity:
    """Validate a bearer access token; never accept identity from client input."""
    tenant_id = _required_env("ENTRA_TENANT_ID")
    api_client_id = _required_env("ENTRA_API_CLIENT_ID")
    if not tenant_id or not api_client_id:
        raise UnauthenticatedError()

    token = _bearer_token(req)
    discovery = _discovery(tenant_id)

    try:
        signing_key = _jwk_client(discovery["jwks_uri"]).get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=api_client_id,
            issuer=discovery["issuer"],
            leeway=CLOCK_LEEWAY_SECONDS,
            options={
                "require": ["exp", "iat", "nbf", "aud", "iss", "tid", "oid", "scp"],
                "verify_signature": True,
                "verify_exp": True,
                "verify_nbf": True,
                "verify_aud": True,
                "verify_iss": True,
            },
        )
    except PyJWKClientConnectionError as exc:
        raise ServiceUnavailableError() from exc
    except jwt.PyJWTError as exc:
        raise UnauthenticatedError() from exc

    if claims.get("tid") != tenant_id:
        raise UnauthenticatedError()

    scopes = str(claims.get("scp", "")).split()
    if REQUIRED_SCOPE not in scopes:
        raise ForbiddenError()

    oid = claims.get("oid")
    tid = claims.get("tid")
    if not isinstance(oid, str) or not oid or not isinstance(tid, str) or not tid:
        raise UnauthenticatedError()

    return Identity(owner_id=f"{tid}:{oid}")
