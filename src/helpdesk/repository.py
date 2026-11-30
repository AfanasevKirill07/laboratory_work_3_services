"""Хранилище тикетов в памяти процесса.

Репозиторий ничего не знает про HTTP, Pydantic-ответы и бизнес-правила:
он только складывает и достаёт тикеты. Если тикета нет — поднимает
``TicketNotFoundError``.
"""

from __future__ import annotations

from helpdesk.exceptions import TicketNotFoundError
from helpdesk.schemas import Ticket


class TicketRepository:
    """Хранит тикеты в памяти процесса."""

    def __init__(self) -> None:
        self._tickets: dict[int, Ticket] = {}
        self._next_id = 1

    def add(self, ticket: Ticket) -> Ticket:
        """Сохранить новый тикет и вернуть сохранённую копию."""
        self._tickets[ticket.id] = ticket
        return ticket

    def get(self, ticket_id: int) -> Ticket:
        """Вернуть тикет или поднять ``TicketNotFoundError``."""
        try:
            return self._tickets[ticket_id]
        except KeyError:
            raise TicketNotFoundError(ticket_id) from None

    def list_all(self) -> list[Ticket]:
        """Вернуть все тикеты (без сортировки и пагинации)."""
        return list(self._tickets.values())

    def update(self, ticket: Ticket) -> Ticket:
        """Заменить сохранённый тикет или поднять ``TicketNotFoundError``."""
        if ticket.id not in self._tickets:
            raise TicketNotFoundError(ticket.id)
        self._tickets[ticket.id] = ticket
        return ticket

    def delete(self, ticket_id: int) -> None:
        """Удалить тикет или поднять ``TicketNotFoundError``."""
        if self._tickets.pop(ticket_id, None) is None:
            raise TicketNotFoundError(ticket_id)

    def next_id(self) -> int:
        """Выдать следующий свободный идентификатор."""
        ticket_id = self._next_id
        self._next_id += 1
        return ticket_id
