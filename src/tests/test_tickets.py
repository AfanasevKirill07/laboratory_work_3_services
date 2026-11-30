"""Тесты сервиса тикетов: весь сценарий из README по шагам."""

from fastapi.testclient import TestClient

from tests.conftest import make_ticket


# --- создание ---------------------------------------------------------------


def test_create_ticket_sets_server_fields(client: TestClient) -> None:
    response = client.post(
        "/tickets",
        json={
            "title": "Не работает VPN",
            "description": "Не подключается из дома",
            "priority": "high",
            "assignee": "ivanov",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["status"] == "open"
    assert body["title"] == "Не работает VPN"
    assert body["priority"] == "high"
    assert body["assignee"] == "ivanov"
    assert body["created_at"]


def test_create_ticket_defaults(client: TestClient) -> None:
    response = client.post("/tickets", json={"title": "Просто тикет"})

    assert response.status_code == 201
    body = response.json()
    assert body["priority"] == "normal"
    assert body["status"] == "open"
    assert body["description"] is None
    assert body["assignee"] is None


def test_create_ticket_ignores_client_supplied_server_fields(
    client: TestClient,
) -> None:
    response = client.post(
        "/tickets",
        json={
            "title": "Тикет",
            "id": 999,
            "status": "closed",
            "created_at": "2000-01-01T00:00:00Z",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["status"] == "open"
    assert not body["created_at"].startswith("2000-01-01")


def test_create_ticket_rejects_empty_title(client: TestClient) -> None:
    assert client.post("/tickets", json={"title": ""}).status_code == 422
    assert client.post("/tickets", json={}).status_code == 422


def test_create_ticket_rejects_unknown_priority(client: TestClient) -> None:
    response = client.post("/tickets", json={"title": "Тикет", "priority": "huge"})
    assert response.status_code == 422


def test_create_ticket_ids_increment(client: TestClient) -> None:
    first = make_ticket(client, title="Первый")
    second = make_ticket(client, title="Второй")
    assert (first["id"], second["id"]) == (1, 2)


# --- список, сортировка, пагинация -----------------------------------------


def test_empty_list(client: TestClient) -> None:
    response = client.get("/tickets")

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "page": 1, "page_size": 5}


def test_list_sorted_by_created_at_desc_by_default(client: TestClient) -> None:
    for title in ("Первый", "Второй", "Третий"):
        make_ticket(client, title=title)

    body = client.get("/tickets").json()

    assert [item["id"] for item in body["items"]] == [3, 2, 1]
    assert body["total"] == 3


def test_list_sorted_by_created_at_asc(client: TestClient) -> None:
    for title in ("Первый", "Второй", "Третий"):
        make_ticket(client, title=title)

    body = client.get("/tickets", params={"order": "asc"}).json()

    assert [item["id"] for item in body["items"]] == [1, 2, 3]


def test_list_sorted_by_priority_not_alphabetically(client: TestClient) -> None:
    make_ticket(client, title="Низкий", priority="low")
    make_ticket(client, title="Срочный", priority="urgent")
    make_ticket(client, title="Обычный", priority="normal")
    make_ticket(client, title="Высокий", priority="high")

    asc = client.get("/tickets", params={"sort_by": "priority", "order": "asc"})
    desc = client.get("/tickets", params={"sort_by": "priority", "order": "desc"})

    assert [item["priority"] for item in asc.json()["items"]] == [
        "low",
        "normal",
        "high",
        "urgent",
    ]
    assert [item["priority"] for item in desc.json()["items"]] == [
        "urgent",
        "high",
        "normal",
        "low",
    ]


def test_pagination_uses_default_page_size(client: TestClient) -> None:
    for index in range(7):
        make_ticket(client, title=f"Тикет {index}")

    body = client.get("/tickets").json()

    assert body["page_size"] == 5
    assert body["total"] == 7
    assert len(body["items"]) == 5


def test_pagination_second_page(client: TestClient) -> None:
    for index in range(5):
        make_ticket(client, title=f"Тикет {index}")

    body = client.get("/tickets", params={"page": 2, "page_size": 2}).json()

    assert body["page"] == 2
    assert body["page_size"] == 2
    assert body["total"] == 5
    assert [item["id"] for item in body["items"]] == [3, 2]


def test_page_size_is_capped_by_settings(client: TestClient) -> None:
    make_ticket(client)

    body = client.get("/tickets", params={"page_size": 1000}).json()

    assert body["page_size"] == 20


def test_invalid_sort_and_order_rejected(client: TestClient) -> None:
    assert client.get("/tickets", params={"sort_by": "title"}).status_code == 422
    assert client.get("/tickets", params={"order": "up"}).status_code == 422
    assert client.get("/tickets", params={"page": 0}).status_code == 422
    assert client.get("/tickets", params={"page_size": 0}).status_code == 422


# --- карточка ---------------------------------------------------------------


def test_get_ticket(client: TestClient) -> None:
    created = make_ticket(client, title="Карточка")

    response = client.get(f"/tickets/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_missing_ticket_returns_404(client: TestClient) -> None:
    response = client.get("/tickets/42")

    assert response.status_code == 404
    assert "detail" in response.json()


# --- изменение --------------------------------------------------------------


def test_patch_changes_only_given_fields(client: TestClient) -> None:
    created = make_ticket(client, title="До", description="старое", assignee="ivanov")

    response = client.patch(
        f"/tickets/{created['id']}",
        json={"description": "новое", "priority": "urgent"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["description"] == "новое"
    assert body["priority"] == "urgent"
    assert body["title"] == "До"
    assert body["assignee"] == "ivanov"
    assert body["created_at"] == created["created_at"]


def test_patch_can_clear_optional_fields(client: TestClient) -> None:
    created = make_ticket(client, assignee="ivanov")

    body = client.patch(f"/tickets/{created['id']}", json={"assignee": None}).json()

    assert body["assignee"] is None


def test_patch_does_not_change_title_or_created_at(client: TestClient) -> None:
    created = make_ticket(client, title="До")

    body = client.patch(
        f"/tickets/{created['id']}",
        json={"title": "После", "created_at": "2000-01-01T00:00:00Z"},
    ).json()

    assert body["title"] == "До"
    assert body["created_at"] == created["created_at"]


def test_patch_allowed_transition(client: TestClient) -> None:
    created = make_ticket(client)
    url = f"/tickets/{created['id']}"

    assert client.patch(url, json={"status": "in_progress"}).json()["status"] == (
        "in_progress"
    )
    assert client.patch(url, json={"status": "resolved"}).json()["status"] == "resolved"
    assert client.patch(url, json={"status": "closed"}).json()["status"] == "closed"


def test_patch_back_transition_is_allowed(client: TestClient) -> None:
    created = make_ticket(client)
    url = f"/tickets/{created['id']}"
    client.patch(url, json={"status": "in_progress"})

    body = client.patch(url, json={"status": "open"}).json()

    assert body["status"] == "open"


def test_patch_forbidden_transition_returns_409(client: TestClient) -> None:
    created = make_ticket(client)

    response = client.patch(
        f"/tickets/{created['id']}", json={"status": "closed"}
    )

    assert response.status_code == 409
    assert "detail" in response.json()
    # статус не изменился
    assert client.get(f"/tickets/{created['id']}").json()["status"] == "open"


def test_patch_from_closed_is_forbidden(client: TestClient) -> None:
    created = make_ticket(client)
    url = f"/tickets/{created['id']}"
    for status_value in ("in_progress", "resolved", "closed"):
        assert client.patch(url, json={"status": status_value}).status_code == 200

    assert client.patch(url, json={"status": "open"}).status_code == 409


def test_patch_missing_ticket_returns_404(client: TestClient) -> None:
    response = client.patch("/tickets/42", json={"priority": "high"})

    assert response.status_code == 404
    assert "detail" in response.json()


def test_patch_unknown_status_returns_422(client: TestClient) -> None:
    created = make_ticket(client)

    response = client.patch(
        f"/tickets/{created['id']}", json={"status": "cancelled"}
    )

    assert response.status_code == 422


# --- удаление ---------------------------------------------------------------


def test_delete_then_get_returns_404(client: TestClient) -> None:
    created = make_ticket(client)
    url = f"/tickets/{created['id']}"

    delete_response = client.delete(url)
    assert delete_response.status_code == 204
    assert delete_response.content == b""

    assert client.get(url).status_code == 404
    assert client.delete(url).status_code == 404


def test_delete_removes_from_list(client: TestClient) -> None:
    first = make_ticket(client, title="Первый")
    make_ticket(client, title="Второй")

    client.delete(f"/tickets/{first['id']}")

    body = client.get("/tickets").json()
    assert body["total"] == 1
    assert [item["id"] for item in body["items"]] == [2]


# --- сквозной сценарий ------------------------------------------------------


def test_full_scenario(client: TestClient) -> None:
    ids = [
        make_ticket(client, title=f"Тикет {index}", priority=priority)["id"]
        for index, priority in enumerate(("low", "urgent", "normal"))
    ]

    # список по приоритету
    body = client.get("/tickets", params={"sort_by": "priority", "order": "asc"}).json()
    assert [item["priority"] for item in body["items"]] == ["low", "normal", "urgent"]

    # вторая страница с уменьшенным размером страницы
    page = client.get("/tickets", params={"page": 2, "page_size": 1}).json()
    assert page["page"] == 2 and page["page_size"] == 1 and page["total"] == 3

    ticket_id = ids[0]
    url = f"/tickets/{ticket_id}"

    # карточка, разрешённый переход, запрещённый переход
    assert client.get(url).json()["id"] == ticket_id
    assert client.patch(url, json={"status": "in_progress"}).status_code == 200
    assert client.patch(url, json={"status": "closed"}).status_code == 409

    # удаление и повторный запрос
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


# --- OpenAPI ----------------------------------------------------------------


def test_all_routes_have_metadata(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()

    operations = [
        (path, method, operation)
        for path, methods in schema["paths"].items()
        for method, operation in methods.items()
    ]
    assert len(operations) == 5
    for path, method, operation in operations:
        assert operation["tags"] == ["tickets"], (path, method)
        assert operation["summary"], (path, method)
    for path, methods in schema["paths"].items():
        for method, operation in methods.items():
            if method != "delete":
                assert "200" in operation["responses"] or (
                    "201" in operation["responses"]
                ), (path, method)
    assert "204" in schema["paths"]["/tickets/{ticket_id}"]["delete"]["responses"]
    assert "201" in schema["paths"]["/tickets"]["post"]["responses"]
