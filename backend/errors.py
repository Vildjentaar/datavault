"""Sanitized application errors that map directly to HTTP responses."""

from __future__ import annotations


class AppError(Exception):
    status_code = 500
    code = "internal_error"
    default_message = "An unexpected error occurred."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)


class InvalidRequestError(AppError):
    status_code = 400
    code = "invalid_request"
    default_message = "The request is invalid."


class UnauthenticatedError(AppError):
    status_code = 401
    code = "unauthenticated"
    default_message = "Authentication is required."


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"
    default_message = "You do not have permission to perform this operation."


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"
    default_message = "Dataset not found."


class PayloadTooLargeError(AppError):
    status_code = 413
    code = "payload_too_large"
    default_message = "The uploaded file exceeds the allowed size."


class ServiceUnavailableError(AppError):
    status_code = 503
    code = "service_unavailable"
    default_message = "A dependent service is temporarily unavailable."
