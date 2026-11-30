"""Исключения предметной области.

Репозиторий и сервис поднимают только эти исключения и ничего не знают про
HTTP. В HTTP-ответы их превращают обработчики из ``helpdesk.handlers``:

* ``TicketNotFoundError``         -> ``404 Not Found``;
* ``InvalidStatusTransitionError`` -> ``409 Conflict``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover - только для аннотаций
    from helpdesk.schemas import TicketStatus


class HelpDeskError(Exception):
    """Базовое исключение сервиса."""


class TicketNotFoundError(HelpDeskError):
    """Тикет с запрошенным идентификатором отсутствует."""

    def __init__(self, ticket_id: int) -> None:
        self.ticket_id = ticket_id
        super().__init__(f"Тикет {ticket_id} не найден")


class InvalidStatusTransitionError(HelpDeskError):
    """Запрошен переход статуса, которого нет в ``ALLOWED_TRANSITIONS``."""

    def __init__(self, current: TicketStatus, target: TicketStatus) -> None:
        self.current = current
        self.target = target
        super().__init__(f"Переход {current.value} -> {target.value} запрещён")
