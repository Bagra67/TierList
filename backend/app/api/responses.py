from typing import Any

from app.constants import messages
from app.core.errors import ErrorResponse

UNAUTHORIZED_RESPONSE: dict[int | str, dict[str, Any]] = {
    401: {"model": ErrorResponse, "description": messages.UNAUTHORIZED_DESCRIPTION}
}

INVALID_CURSOR_RESPONSE: dict[int | str, dict[str, Any]] = {
    400: {"model": ErrorResponse, "description": messages.INVALID_CURSOR_DESCRIPTION}
}

TEMPLATE_CREATION_LIMIT_RESPONSE: dict[int | str, dict[str, Any]] = {
    429: {
        "model": ErrorResponse,
        "description": messages.TEMPLATE_CREATION_LIMIT_REACHED_DESCRIPTION,
    }
}

ACCOUNT_EXPORT_TOO_SOON_RESPONSE: dict[int | str, dict[str, Any]] = {
    429: {"model": ErrorResponse, "description": messages.ACCOUNT_EXPORT_TOO_SOON_DESCRIPTION}
}

SUPER_ADMIN_RESPONSES: dict[int | str, dict[str, Any]] = {
    **UNAUTHORIZED_RESPONSE,
    403: {"model": ErrorResponse, "description": messages.SUPER_ADMIN_REQUIRED_DESCRIPTION},
}
