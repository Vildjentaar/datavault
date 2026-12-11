"""Token-validation tests for the Entra identity boundary."""

from __future__ import annotations

import time
from types import SimpleNamespace
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

import identity
from errors import ForbiddenError, UnauthenticatedError
from identity import Identity, resolve_identity

TENANT_ID = "a88d8e0f-7c8f-4d9c-bbb4-f946e379996a"  # gitleaks:allow - public tenant identifier
API_CLIENT_ID = (
    "297c449a-23d0-4a92-a2f0-9297a17e246c"  # gitleaks:allow - public application identifier
)
SPA_CLIENT_ID = (
    "e6aafbb2-c2e3-4093-83ad-840200ad5723"  # gitleaks:allow - public application identifier
)
USER_OID = "152a95cd-4c3b-4376-8ff5-5cb99206734e"  # gitleaks:allow - synthetic test object id
ISSUER = f"https://login.microsoftonline.com/{TENANT_ID}/v2.0"
JWKS_URI = f"https://login.microsoftonline.com/{TENANT_ID}/discovery/v2.0/keys"

_PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_PRIVATE_PEM = _PRIVATE_KEY.private_bytes(
    serialization.Encoding.PEM,
    serialization.PrivateFormat.PKCS8,
    serialization.NoEncryption(),
)
_OTHER_PRIVATE_PEM = rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(
    serialization.Encoding.PEM,
    serialization.PrivateFormat.PKCS8,
    serialization.NoEncryption(),
)
_PUBLIC_KEY = _PRIVATE_KEY.public_key()


def _claims(**overrides: Any) -> dict[str, Any]:
    now = int(time.time())
    base = {
        "iss": ISSUER,
        "aud": API_CLIENT_ID,
        "exp": now + 300,
        "nbf": now - 5,
        "iat": now - 5,
        "tid": TENANT_ID,
        "oid": USER_OID,
        "scp": "access_as_user",
        "ver": "2.0",
    }
    base.update(overrides)
    return base


def _sign(claims: dict[str, Any], key: bytes = _PRIVATE_PEM) -> str:
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": "test-key"})


def _request(token: str | None) -> SimpleNamespace:
    headers = {"Authorization": f"Bearer {token}"} if token is not None else {}
    return SimpleNamespace(headers=headers)


@pytest.fixture
def validator(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENTRA_TENANT_ID", TENANT_ID)
    monkeypatch.setenv("ENTRA_API_CLIENT_ID", API_CLIENT_ID)
    monkeypatch.setattr(
        identity,
        "_discovery",
        lambda tenant_id: {"issuer": ISSUER, "jwks_uri": JWKS_URI},
    )
    monkeypatch.setattr(
        identity,
        "_jwk_client",
        lambda jwks_uri: SimpleNamespace(
            get_signing_key_from_jwt=lambda token: SimpleNamespace(key=_PUBLIC_KEY)
        ),
    )


def test_valid_access_token_maps_to_tid_oid_owner(validator: None) -> None:
    result = resolve_identity(_request(_sign(_claims())))

    assert result == Identity(owner_id=f"{TENANT_ID}:{USER_OID}")


def test_missing_authorization_header_is_rejected(validator: None) -> None:
    with pytest.raises(UnauthenticatedError):
        resolve_identity(_request(None))


def test_expired_token_is_rejected(validator: None) -> None:
    now = int(time.time())
    with pytest.raises(UnauthenticatedError):
        resolve_identity(_request(_sign(_claims(exp=now - 120, nbf=now - 300, iat=now - 300))))


def test_invalid_signature_is_rejected(validator: None) -> None:
    with pytest.raises(UnauthenticatedError):
        resolve_identity(_request(_sign(_claims(), key=_OTHER_PRIVATE_PEM)))


def test_wrong_audience_is_rejected(validator: None) -> None:
    with pytest.raises(UnauthenticatedError):
        resolve_identity(_request(_sign(_claims(aud=SPA_CLIENT_ID))))


def test_wrong_tenant_claim_is_rejected(validator: None) -> None:
    with pytest.raises(UnauthenticatedError):
        resolve_identity(_request(_sign(_claims(tid="11111111-1111-1111-1111-111111111111"))))


def test_wrong_issuer_is_rejected(validator: None) -> None:
    with pytest.raises(UnauthenticatedError):
        resolve_identity(
            _request(_sign(_claims(iss="https://login.microsoftonline.com/other/v2.0")))
        )


def test_missing_scope_is_forbidden(validator: None) -> None:
    with pytest.raises(ForbiddenError):
        resolve_identity(_request(_sign(_claims(scp="openid profile"))))


def test_absent_scope_claim_is_rejected(validator: None) -> None:
    claims = _claims()
    del claims["scp"]
    with pytest.raises(UnauthenticatedError):
        resolve_identity(_request(_sign(claims)))


def test_absent_user_identifier_is_rejected(validator: None) -> None:
    claims = _claims()
    del claims["oid"]
    with pytest.raises(UnauthenticatedError):
        resolve_identity(_request(_sign(claims)))


def test_unsigned_token_is_rejected(validator: None) -> None:
    unsigned = jwt.encode(_claims(), None, algorithm="none")
    with pytest.raises(UnauthenticatedError):
        resolve_identity(_request(unsigned))


def test_missing_validator_configuration_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ENTRA_TENANT_ID", raising=False)
    monkeypatch.delenv("ENTRA_API_CLIENT_ID", raising=False)

    with pytest.raises(UnauthenticatedError):
        resolve_identity(_request(_sign(_claims())))
