"""HTTP-эндпоинты сервиса тикетов.

Тело каждого эндпоинта только вызывает сервис: правила, сортировка,
пагинация и проверка переходов живут в ``helpdesk.service``, а исключения
превращаются в ответы обработчиками из ``helpdesk.handlers``.
"""

from fastapi import APIRouter, Depends, Query, status

from helpdesk.dependencies import get_service
from helpdesk.schemas import Ticket, TicketCreate, TicketPage, TicketUpdate
from helpdesk.service import TicketService

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post(
    "",
    response_model=Ticket,
    status_code=status.HTTP_201_CREATED,
    summary="Создать тикет",
)
def create_ticket(
    payload: TicketCreate,
    service: TicketService = Depends(get_service),
) -> Ticket:
    """Создать тикет в статусе ``open``; ``id``, ``status``, ``created_at`` — сервер."""
    return service.create_ticket(payload)


@router.get(
    "",
    response_model=TicketPage,
    status_code=status.HTTP_200_OK,
    summary="Получить список тикетов",
)
def list_tickets(
    sort_by: str = Query("created_at", pattern="^(created_at|priority)$"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    page: int = Query(1, ge=1),
    page_size: int | None = Query(None, ge=1),
    service: TicketService = Depends(get_service),
) -> TicketPage:
    """Отсортированный список с пагинацией; ``total`` — размер до пагинации."""
    return service.list_tickets(
        sort_by=sort_by,
        order=order,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{ticket_id}",
    response_model=Ticket,
    status_code=status.HTTP_200_OK,
    summary="Получить тикет по id",
)
def get_ticket(
    ticket_id: int,
    service: TicketService = Depends(get_service),
) -> Ticket:
    """Вернуть тикет или ``404``, если его нет."""
    return service.get_ticket(ticket_id)


@router.patch(
    "/{ticket_id}",
    response_model=Ticket,
    status_code=status.HTTP_200_OK,
    summary="Изменить часть данных тикета",
)
def update_ticket(
    ticket_id: int,
    changes: TicketUpdate,
    service: TicketService = Depends(get_service),
) -> Ticket:
    """Изменить переданные поля; запрещённый переход статуса — ``409``."""
    return service.update_ticket(ticket_id, changes)


@router.delete(
    "/{ticket_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить тикет",
)
def delete_ticket(
    ticket_id: int,
    service: TicketService = Depends(get_service),
) -> None:
    """Удалить тикет; повторный запрос вернёт ``404``."""
    service.delete_ticket(ticket_id)
