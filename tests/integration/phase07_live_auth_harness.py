"""Authorized live Entra authentication harness for the deployed Phase 07 API.

Uses the signed-in Azure CLI user's real Entra access token for the DataVault API
scope (the Azure CLI is a public client; no token or credential is printed or
persisted). The browser SPA uses the same API scope through MSAL PKCE.

Cross-user isolation needs a second permitted Entra account. It is not automated
here because only one account is available in this tenant.

Run:
    .venv\\Scripts\\python.exe tests/integration/phase07_live_auth_harness.py
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "valid_demo.csv"

API_BASE_URL = os.environ.get(
    "DATAVAULT_API_BASE_URL", "https://datavault-prod-api-ca7926.azurewebsites.net/api"
).rstrip("/")
API_SCOPE = os.environ.get(
    "DATAVAULT_API_SCOPE", "api://297c449a-23d0-4a92-a2f0-9297a17e246c/access_as_user"
)
POLL_TIMEOUT_SECONDS = 90


def acquire_token() -> str:
    result = subprocess.run(  # noqa: S602 - operator-local Azure CLI
        [  # noqa: S607 - resolved from PATH
            "az",
            "account",
            "get-access-token",
            "--scope",
            API_SCOPE,
            "--query",
            "accessToken",
            "-o",
            "tsv",
        ],
        capture_output=True,
        text=True,
        shell=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().splitlines()
        raise RuntimeError(f"Token acquisition failed: {detail[0] if detail else 'unknown error'}")
    return result.stdout.strip()


def token_summary(token: str) -> dict[str, object]:
    payload = token.split(".")[1]
    payload += "=" * (-len(payload) % 4)
    claims = json.loads(base64.urlsafe_b64decode(payload))
    return {
        "aud": claims.get("aud"),
        "scp": claims.get("scp"),
        "ver": claims.get("ver"),
        "tid_present": bool(claims.get("tid")),
        "oid_present": bool(claims.get("oid")),
    }


def _request(
    method: str,
    path: str,
    token: str | None = None,
    body: bytes | None = None,
    content_type: str | None = None,
) -> tuple[int, bytes, dict[str, str]]:
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if content_type:
        headers["Content-Type"] = content_type
    request = urllib.request.Request(  # noqa: S310 - fixed API host
        f"{API_BASE_URL}{path}", data=body, headers=headers, method=method
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:  # noqa: S310 - fixed API host
            return response.status, response.read(), dict(response.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers)


def _request_with_retry(
    method: str,
    path: str,
    token: str | None = None,
    body: bytes | None = None,
    content_type: str | None = None,
) -> tuple[int, bytes, dict[str, str]]:
    """Retry only transient platform/cloud rejections; the request is safe to repeat."""
    result = (0, b"", {})
    for attempt in range(6):
        result = _request(method, path, token=token, body=body, content_type=content_type)
        if result[0] not in {429, 503}:
            return result
        time.sleep(5 * (attempt + 1))
    return result


def _multipart(filename: str, content: bytes) -> tuple[bytes, str]:
    boundary = f"----datavault{uuid.uuid4().hex}"
    body = (
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            "Content-Type: text/csv\r\n\r\n"
        ).encode()
        + content
        + f"\r\n--{boundary}--\r\n".encode()
    )
    return body, f"multipart/form-data; boundary={boundary}"


def main() -> int:
    token = acquire_token()
    print("token claims:", token_summary(token))

    status, _, _ = _request_with_retry("GET", "/datasets")
    assert status == 401, f"Unauthenticated request returned {status}"
    print("unauthenticated GET /datasets -> 401")

    content = FIXTURE.read_bytes()
    body, content_type = _multipart("valid_demo.csv", content)
    status, response_body, _ = _request_with_retry(
        "POST", "/datasets", token=token, body=body, content_type=content_type
    )
    assert status == 202, f"Upload returned {status}"
    created = json.loads(response_body)
    dataset_id = created["dataset_id"]
    print("authenticated upload -> 202 PENDING")

    try:
        deadline = time.time() + POLL_TIMEOUT_SECONDS
        detail: dict[str, object] = {}
        while time.time() < deadline:
            status, response_body, _ = _request_with_retry(
                "GET", f"/datasets/{dataset_id}", token=token
            )
            assert status == 200, f"Detail returned {status}"
            detail = json.loads(response_body)
            if detail.get("status") in {"READY", "FAILED"}:
                break
            time.sleep(3)
        assert detail.get("status") == "READY", detail.get("status")
        profile = detail["profile"]
        assert profile["row_count"] == 3
        assert profile["column_count"] == 3
        print("detail -> READY with 3 rows / 3 columns")

        status, response_body, _ = _request_with_retry("GET", "/datasets?limit=10", token=token)
        assert status == 200
        assert dataset_id in {item["dataset_id"] for item in json.loads(response_body)["items"]}
        print("list -> owner record present")

        status, response_body, _ = _request_with_retry(
            "GET", f"/datasets/{dataset_id}/download", token=token
        )
        assert status == 200
        download = json.loads(response_body)
        assert download["expires_in"] == 60
        with urllib.request.urlopen(  # noqa: S310 - short-lived S3 URL
            download["download_url"], timeout=60
        ) as response:
            downloaded = response.read()
        assert downloaded == content
        print("download -> byte-equal")

        status, _, _ = _request_with_retry("DELETE", f"/datasets/{dataset_id}", token=token)
        assert status == 204, f"Delete returned {status}"
        status, _, _ = _request_with_retry("GET", f"/datasets/{dataset_id}", token=token)
        assert status == 404, f"Deleted detail returned {status}"
        dataset_id = ""
        print("delete -> 204, subsequent detail -> 404")
    finally:
        if dataset_id:
            _request_with_retry("DELETE", f"/datasets/{dataset_id}", token=token)

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"assertion failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
