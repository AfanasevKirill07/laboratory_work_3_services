"""Превращение исключений предметной области в HTTP-ответы.

Обработчики регистрируются на приложении один раз, поэтому эндпоинтам не
нужно ловить исключения и собирать JSON с ошибкой.
"""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from helpdesk.exceptions import InvalidStatusTransitionError, TicketNotFoundError


def ticket_not_found_handler(
    request: Request, exc: TicketNotFoundError
) -> JSONResponse:
    """``TicketNotFoundError`` -> ``404`` с телом ``{"detail": "..."}``."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc)},
    )


def invalid_transition_handler(
    request: Request, exc: InvalidStatusTransitionError
) -> JSONResponse:
    """``InvalidStatusTransitionError`` -> ``409`` с телом ``{"detail": "..."}``."""
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": str(exc)},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Подключить обработчики к приложению."""
    app.add_exception_handler(TicketNotFoundError, ticket_not_found_handler)
    app.add_exception_handler(
        InvalidStatusTransitionError, invalid_transition_handler
    )
