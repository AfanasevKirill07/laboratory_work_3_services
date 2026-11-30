"""Фикстуры тестов.

Каждый тест получает своё приложение и свой пустой репозиторий: зависимость
``get_repository`` подменяется через ``dependency_overrides``, поэтому тесты
не делят состояние.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from helpdesk.dependencies import get_repository
from helpdesk.main import create_app
from helpdesk.repository import TicketRepository


@pytest.fixture
def repository() -> TicketRepository:
    """Пустой репозиторий для одного теста."""
    return TicketRepository()


@pytest.fixture
def client(repository: TicketRepository) -> Iterator[TestClient]:
    """HTTP-клиент с подменённым репозиторием."""
    app = create_app()
    app.dependency_overrides[get_repository] = lambda: repository
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def make_ticket(client: TestClient, **payload) -> dict:
    """Создать тикет через API и вернуть тело ответа."""
    body = {"title": "Тестовый тикет", **payload}
    response = client.post("/tickets", json=body)
    assert response.status_code == 201, response.text
    return response.json()
