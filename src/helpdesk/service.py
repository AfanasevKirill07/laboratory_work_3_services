"""Бизнес-логика сервиса тикетов.

Сервис знает про настройки, правила переходов статуса, сортировку и
пагинацию. Данные он берёт из репозитория, а вместо HTTP-ошибок поднимает
исключения предметной области.
"""

from __future__ import annotations

from datetime import datetime, timezone

from helpdesk.config import Settings
from helpdesk.exceptions import InvalidStatusTransitionError
from helpdesk.repository import TicketRepository
from helpdesk.schemas import (
    Priority,
    Ticket,
    TicketCreate,
    TicketPage,
    TicketStatus,
    TicketUpdate,
)

#: Разрешённые переходы статуса. Перехода нет в таблице — переход запрещён.
ALLOWED_TRANSITIONS: dict[TicketStatus, frozenset[TicketStatus]] = {
    TicketStatus.open: frozenset({TicketStatus.in_progress}),
    TicketStatus.in_progress: frozenset({TicketStatus.resolved, TicketStatus.open}),
    TicketStatus.resolved: frozenset({TicketStatus.closed, TicketStatus.in_progress}),
    TicketStatus.closed: frozenset(),
}

#: Порядок важности приоритетов: от менее срочного к более срочному.
#: Используется для сортировки, потому что алфавитный порядок строк неверен.
PRIORITY_ORDER: tuple[Priority, ...] = (
    Priority.low,
    Priority.normal,
    Priority.high,
    Priority.urgent,
)

PRIORITY_RANK: dict[Priority, int] = {
    priority: rank for rank, priority in enumerate(PRIORITY_ORDER)
}

#: Поля ``TicketUpdate``, которые разрешено менять через PATCH.
PATCHABLE_FIELDS: frozenset[str] = frozenset(
    {"description", "priority", "assignee", "status"}
)

SORTABLE_FIELDS: frozenset[str] = frozenset({"created_at", "priority"})
SORT_ORDERS: frozenset[str] = frozenset({"asc", "desc"})


def _sort_key(ticket: Ticket, sort_by: str) -> tuple[object, int]:
    """Ключ сортировки: выбранное поле плюс ``id`` для устойчивого порядка."""
    if sort_by == "priority":
        return (PRIORITY_RANK[ticket.priority], ticket.id)
    return (ticket.created_at, ticket.id)


class TicketService:
    """Правила работы с тикетами поверх репозитория."""

    def __init__(self, repository: TicketRepository, settings: Settings) -> None:
        self._repository = repository
        self._settings = settings

    # --- команды ---------------------------------------------------------

    def create_ticket(self, payload: TicketCreate) -> Ticket:
        """Создать тикет: ``id``, ``status`` и ``created_at`` задаёт сервер."""
        ticket = Ticket(
            id=self._repository.next_id(),
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
            status=TicketStatus.open,
            assignee=payload.assignee,
            created_at=datetime.now(timezone.utc),
        )
        return self._repository.add(ticket)

    def update_ticket(self, ticket_id: int, changes: TicketUpdate) -> Ticket:
        """Применить переданные поля и проверить переход статуса."""
        ticket = self._repository.get(ticket_id)
        patch = self._collect_patch(changes)

        if "status" in patch:
            # Значение пришло явно: проверяем по таблице переходов, даже если
            # клиент прислал текущий статус — такого перехода в таблице нет.
            self._ensure_transition_allowed(ticket.status, patch["status"])

        updated = ticket.model_copy(update=patch) if patch else ticket
        return self._repository.update(updated)

    def delete_ticket(self, ticket_id: int) -> None:
        """Удалить тикет (``TicketNotFoundError``, если его нет)."""
        self._repository.delete(ticket_id)

    # --- запросы ---------------------------------------------------------

    def get_ticket(self, ticket_id: int) -> Ticket:
        """Вернуть тикет или поднять ``TicketNotFoundError``."""
        return self._repository.get(ticket_id)

    def list_tickets(
        self,
        sort_by: str,
        order: str,
        page: int,
        page_size: int | None,
    ) -> TicketPage:
        """Отсортировать список и вернуть запрошенную страницу."""
        if sort_by not in SORTABLE_FIELDS:
            raise ValueError(f"Нельзя сортировать по полю {sort_by!r}")
        if order not in SORT_ORDERS:
            raise ValueError(f"Неизвестное направление сортировки {order!r}")

        effective_page_size = self._resolve_page_size(page_size)
        effective_page = max(page, 1)

        tickets = self._repository.list_all()
        tickets.sort(
            key=lambda ticket: _sort_key(ticket, sort_by),
            reverse=order == "desc",
        )

        total = len(tickets)
        start = (effective_page - 1) * effective_page_size
        stop = start + effective_page_size
        return TicketPage(
            items=tickets[start:stop],
            total=total,
            page=effective_page,
            page_size=effective_page_size,
        )

    # --- внутренние помощники -------------------------------------------

    @staticmethod
    def _collect_patch(changes: TicketUpdate) -> dict[str, object]:
        """Оставить только реально переданные и разрешённые к правке поля.

        ``description`` и ``assignee`` можно очистить, передав ``null``.
        ``priority`` и ``status`` обязательны у тикета, поэтому ``null``
        для них означает «поле не меняем».
        """
        patch: dict[str, object] = {}
        for field, value in changes.model_dump(exclude_unset=True).items():
            if field not in PATCHABLE_FIELDS:
                continue
            if field in {"priority", "status"} and value is None:
                continue
            patch[field] = value
        return patch

    def _resolve_page_size(self, page_size: int | None) -> int:
        """Взять значение по умолчанию и ограничить сверху настройками."""
        if page_size is None:
            page_size = self._settings.default_page_size
        return max(1, min(page_size, self._settings.max_page_size))

    @staticmethod
    def _ensure_transition_allowed(
        current: TicketStatus, target: TicketStatus
    ) -> None:
        """Поднять ``InvalidStatusTransitionError`` для запрещённого перехода."""
        if target not in ALLOWED_TRANSITIONS.get(current, frozenset()):
            raise InvalidStatusTransitionError(current, target)
