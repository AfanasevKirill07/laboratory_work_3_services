"""Сборка приложения и точка входа.

Запуск::

    uvicorn helpdesk.main:app --app-dir src --reload

Swagger UI: http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI

from helpdesk.handlers import register_exception_handlers
from helpdesk.routers import router as tickets_router

DESCRIPTION = (
    "Внутренний сервис регистрации и обработки тикетов техподдержки. "
    "Хранилище — в памяти процесса: перезапуск очищает тикеты."
)


def create_app() -> FastAPI:
    """Собрать приложение: обработчики исключений и маршруты."""
    app = FastAPI(
        title="HelpDesk Lite",
        description=DESCRIPTION,
        version="1.0.0",
    )
    register_exception_handlers(app)
    app.include_router(tickets_router)
    return app


app = create_app()
