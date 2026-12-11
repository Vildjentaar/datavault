"""Central identity-resolution boundary.

Phase 06 intentionally has no trusted token source, so every dataset request is
unauthenticated. Phase 07 replaces ``resolve_identity`` with Microsoft Entra ID
access-token validation and derives ``owner_id`` from the validated ``tid``/``oid``
claims. Callers must never accept an owner identifier from request input.
"""

from __future__ import annotations

from dataclasses import dataclass

import azure.functions as func

from errors import UnauthenticatedError


@dataclass(frozen=True)
class Identity:
    owner_id: str

    def __post_init__(self) -> None:
        if not self.owner_id or "/" in self.owner_id or "\\" in self.owner_id:
            raise ValueError("Identity owner_id must be non-empty and contain no path separators.")


def resolve_identity(req: func.HttpRequest) -> Identity:
    del req
    raise UnauthenticatedError()
