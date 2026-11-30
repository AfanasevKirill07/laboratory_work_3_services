"""Цепочка зависимостей FastAPI: настройки -> репозиторий -> сервис."""

from functools import lru_cache

from fastapi import Depends

from helpdesk.config import Settings, get_settings
from helpdesk.repository import TicketRepository
from helpdesk.service import TicketService


@lru_cache
def get_repository() -> TicketRepository:
    """Один репозиторий на процесс: хранилище живёт, пока живёт приложение."""
    return TicketRepository()


def get_service(
    repository: TicketRepository = Depends(get_repository),
    settings: Settings = Depends(get_settings),
) -> TicketService:
    """Собрать сервис из репозитория и настроек."""
    return TicketService(repository, settings)
