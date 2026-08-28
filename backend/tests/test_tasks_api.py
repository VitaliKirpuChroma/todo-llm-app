"""End-to-end tests for the task CRUD endpoints."""


def _create(client, **overrides) -> dict:
    payload = {"title": "Buy milk"}
    payload.update(overrides)
    response = client.post("/api/tasks", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_health_reports_status_and_llm_flag(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    # The key is blanked in conftest, so the flag is deterministically false.
    assert response.json() == {"status": "ok", "llm_configured": False}


def test_create_task_applies_defaults(client):
    task = _create(client, title="  Buy milk  ")

    assert task["id"] > 0
    assert task["title"] == "Buy milk"
    assert task["description"] == ""
    assert task["due_date"] is None
    assert task["priority"] == "medium"
    assert task["completed"] is False
    assert task["created_at"] and task["updated_at"]


def test_create_task_accepts_all_fields(client):
    task = _create(
        client,
        title="Pay rent",
        description="Bank transfer",
        due_date="2026-09-01T15:00:00+00:00",
        priority="high",
    )

    assert task["description"] == "Bank transfer"
    assert task["due_date"] == "2026-09-01T15:00:00Z"
    assert task["priority"] == "high"


def test_list_returns_newest_first(client):
    first = _create(client, title="First")
    second = _create(client, title="Second")

    ids = [task["id"] for task in client.get("/api/tasks").json()]

    assert ids == [second["id"], first["id"]]


def test_list_filters_by_completed(client):
    open_task = _create(client, title="Open")
    done_task = _create(client, title="Done")
    client.patch(f"/api/tasks/{done_task['id']}", json={"completed": True})

    done = client.get("/api/tasks", params={"completed": "true"}).json()
    todo = client.get("/api/tasks", params={"completed": "false"}).json()

    assert [task["id"] for task in done] == [done_task["id"]]
    assert [task["id"] for task in todo] == [open_task["id"]]


def test_patch_updates_only_supplied_fields(client):
    task = _create(client, title="Old", description="Keep me")

    response = client.patch(f"/api/tasks/{task['id']}", json={"title": "New"})

    assert response.status_code == 200
    assert response.json()["title"] == "New"
    assert response.json()["description"] == "Keep me"


def test_patch_toggles_completed(client):
    task = _create(client)

    toggled = client.patch(f"/api/tasks/{task['id']}", json={"completed": True}).json()
    assert toggled["completed"] is True

    restored = client.patch(f"/api/tasks/{task['id']}", json={"completed": False}).json()
    assert restored["completed"] is False


def test_patch_can_clear_the_due_date(client):
    task = _create(client, due_date="2026-09-01T15:00:00+00:00")

    response = client.patch(f"/api/tasks/{task['id']}", json={"due_date": None})

    assert response.json()["due_date"] is None


def test_patch_unknown_task_returns_404(client):
    response = client.patch("/api/tasks/999", json={"title": "Nope"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_delete_removes_the_task(client):
    task = _create(client)

    assert client.delete(f"/api/tasks/{task['id']}").status_code == 204
    assert client.get("/api/tasks").json() == []


def test_delete_unknown_task_returns_404(client):
    assert client.delete("/api/tasks/999").status_code == 404


def test_blank_title_is_rejected(client):
    assert client.post("/api/tasks", json={"title": "   "}).status_code == 422


def test_missing_title_is_rejected(client):
    assert client.post("/api/tasks", json={"description": "x"}).status_code == 422


def test_overlong_title_is_rejected(client):
    assert client.post("/api/tasks", json={"title": "x" * 201}).status_code == 422


def test_unknown_field_is_rejected(client):
    response = client.post("/api/tasks", json={"title": "Buy milk", "colour": "red"})

    assert response.status_code == 422


def test_invalid_priority_is_rejected(client):
    assert client.post("/api/tasks", json={"title": "x", "priority": "urgent"}).status_code == 422


def test_patch_cannot_null_a_required_field(client):
    task = _create(client)

    assert client.patch(f"/api/tasks/{task['id']}", json={"title": None}).status_code == 422


def test_patch_with_an_empty_body_is_rejected(client):
    task = _create(client)

    assert client.patch(f"/api/tasks/{task['id']}", json={}).status_code == 422


def test_due_date_without_an_offset_is_rejected(client):
    """A naive datetime is ambiguous; silently reading it as UTC shifts the task."""
    response = client.post(
        "/api/tasks", json={"title": "Pay rent", "due_date": "2026-09-01T15:00:00"}
    )

    assert response.status_code == 422
