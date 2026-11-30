"""Consistent error envelope for every failure response.

{"error": {"status": 400, "code": "invalid", "message": "...", "details": {...}}}
"""
from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler


def custom_exception_handler(exc, context):
    if isinstance(exc, ProtectedError):
        return Response(
            {
                "error": {
                    "status": status.HTTP_409_CONFLICT,
                    "code": "conflict",
                    "message": "Cannot delete this record because other records depend on it.",
                }
            },
            status=status.HTTP_409_CONFLICT,
        )

    response = drf_exception_handler(exc, context)
    if response is None:
        return None  # Unhandled -> Django returns a 500

    details = None
    if response.status_code == status.HTTP_400_BAD_REQUEST:
        message = "Invalid input data."
        details = response.data
    elif isinstance(response.data, dict) and "detail" in response.data:
        message = str(response.data["detail"])
    else:
        message = "Request failed."

    error = {
        "status": response.status_code,
        "code": getattr(exc, "default_code", "error"),
        "message": message,
    }
    if details is not None:
        error["details"] = details
    response.data = {"error": error}
    return response
