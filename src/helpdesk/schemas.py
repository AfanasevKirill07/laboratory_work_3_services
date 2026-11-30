"""Контракт данных тикета техподдержки.

Все модели — Pydantic. Enum-поля сериализуются строками.

Поля тикета
-----------
=============  ==============  ==================================================
Поле           Кто задаёт      Правило
=============  ==============  ==================================================
``id``         сервер          целое, выдаётся репозиторием по порядку
``title``      клиент          обязательное, непустая строка
``description`` клиент         необязательное, по умолчанию ``null``
``priority``   клиент          ``low`` | ``normal`` | ``high`` | ``urgent``,
                               по умолчанию ``normal``
``status``     сервер/клиент   новому тикету всегда ``open``; дальше меняется
                               только через PATCH по таблице переходов
``assignee``   клиент          необязательное, по умолчанию ``null``
``created_at`` сервер          момент создания, ISO-8601
=============  ==============  ==================================================

Создание (``TicketCreate``)
---------------------------
Клиент передаёт ``title`` (обязательно), ``description``, ``priority``,
``assignee``. ``id``, ``status`` и ``created_at`` клиент не присылает —
их вычисляет сервер. Новый тикет создаётся в статусе ``open``.

Изменение (``TicketUpdate``)
----------------------------
Все поля необязательные, меняются только переданные:
``description``, ``priority``, ``assignee``, ``status``.
``id``, ``title``, ``created_at`` через PATCH не меняются.
Поле ``null`` очищает необязательное значение (например, ``assignee``).
Поля, которых нет в модели (``id``, ``title``, ``created_at`` и любые
неизвестные), игнорируются: через PATCH они не меняются.

Разрешённые переходы статуса (``ALLOWED_TRANSITIONS`` в ``service.py``)
---------------------------------------------------------------------
================  =====================================
Текущий статус    Куда можно перейти
================  =====================================
``open``          ``in_progress``
``in_progress``   ``resolved``, ``open``
``resolved``      ``closed``, ``in_progress``
``closed``        никуда
================  =====================================

Переход, которого нет в таблице (в том числе «переход» в тот же статус),
отклоняется с ``409 Conflict``.

Список, сортировка, пагинация (``GET /tickets``)
------------------------------------------------
* ``sort_by``: ``created_at`` (по умолчанию) или ``priority``;
* ``order``: ``desc`` (по умолчанию) или ``asc``;
* ``page``: от 1, по умолчанию ``1``;
* ``page_size``: от 1; если не передан — ``settings.default_page_size`` (5),
  если больше ``settings.max_page_size`` (20) — уменьшается до максимума.

Сортировка по ``priority`` идёт по важности, а не по алфавиту:
``low`` < ``normal`` < ``high`` < ``urgent``.
Ответ — ``TicketPage``: ``items``, ``total`` (до пагинации), ``page``,
``page_size``.

Коды ответов
------------
* тикет создан — ``201`` и объект ``Ticket``;
* список/карточка/изменение — ``200`` и объект ``Ticket`` / ``TicketPage``;
* тикет не найден — ``404``, тело ``{"detail": "..."}``;
* запрещённый переход статуса — ``409``, тело ``{"detail": "..."}``;
* тикет удалён — ``204`` без тела;
* недопустимые ``sort_by`` / ``order`` / ``page`` / ``page_size`` —
  ``422`` от валидации запроса.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class Priority(str, Enum):
    """Приоритет тикета."""

    low = "low"
    normal = "normal"
    high = "high"
    urgent = "urgent"


class TicketStatus(str, Enum):
    """Статус тикета."""

    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"
    closed = "closed"


class TicketCreate(BaseModel):
    """Тело запроса на создание тикета."""

    title: str = Field(min_length=1)
    description: str | None = None
    priority: Priority = Priority.normal
    assignee: str | None = None


class TicketUpdate(BaseModel):
    """Тело запроса на частичное изменение тикета."""

    description: str | None = None
    priority: Priority | None = None
    assignee: str | None = None
    status: TicketStatus | None = None


class Ticket(BaseModel):
    """Тикет в ответе API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    priority: Priority
    status: TicketStatus
    assignee: str | None
    created_at: datetime


class TicketPage(BaseModel):
    """Страница списка тикетов."""

    items: list[Ticket]
    total: int
    page: int
    page_size: int
