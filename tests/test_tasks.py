"""End-to-end tests for the Task Management API.

Each test runs against an in-memory SQLite database, so tests are
isolated and leave no state behind on disk.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app import create_app, db


@pytest.fixture()
def client():
    app = create_app(database_uri="sqlite:///:memory:")
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client
    with app.app_context():
        db.session.remove()
        db.drop_all()


def make_payload(**overrides):
    payload = {
        "title": "Review case file",
        "description": "Review documents for case 123",
        "status": "pending",
        "due_date": (datetime.utcnow() + timedelta(days=1)).isoformat(),
    }
    payload.update(overrides)
    return payload


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------


def test_create_task_success(client):
    response = client.post("/tasks", json=make_payload())
    assert response.status_code == 201
    body = response.get_json()
    assert body["title"] == "Review case file"
    assert body["status"] == "pending"
    assert isinstance(body["id"], int)
    assert body["due_date"]
    assert body["created_at"]


def test_create_task_allows_missing_description(client):
    payload = make_payload()
    payload.pop("description")
    response = client.post("/tasks", json=payload)
    assert response.status_code == 201
    assert response.get_json()["description"] is None


def test_create_task_rejects_missing_title(client):
    response = client.post("/tasks", json=make_payload(title=""))
    assert response.status_code == 400
    assert "title" in response.get_json()["error"]


def test_create_task_rejects_invalid_status(client):
    response = client.post("/tasks", json=make_payload(status="banana"))
    assert response.status_code == 400
    assert "status" in response.get_json()["error"]


def test_create_task_rejects_invalid_due_date(client):
    response = client.post("/tasks", json=make_payload(due_date="not-a-date"))
    assert response.status_code == 400
    assert "due_date" in response.get_json()["error"]


def test_create_task_rejects_missing_due_date(client):
    payload = make_payload()
    payload.pop("due_date")
    response = client.post("/tasks", json=payload)
    assert response.status_code == 400


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------


def test_list_tasks_returns_all(client):
    client.post("/tasks", json=make_payload(title="Task 1"))
    client.post("/tasks", json=make_payload(title="Task 2"))
    response = client.get("/tasks")
    assert response.status_code == 200
    body = response.get_json()
    assert len(body) == 2
    titles = {t["title"] for t in body}
    assert titles == {"Task 1", "Task 2"}


def test_list_tasks_empty(client):
    response = client.get("/tasks")
    assert response.status_code == 200
    assert response.get_json() == []


def test_get_task_by_id(client):
    created = client.post("/tasks", json=make_payload()).get_json()
    response = client.get(f"/tasks/{created['id']}")
    assert response.status_code == 200
    assert response.get_json()["id"] == created["id"]


def test_get_task_not_found_returns_404(client):
    response = client.get("/tasks/9999")
    assert response.status_code == 404
    assert response.get_json()["error"] == "Task not found"


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------


def test_update_status_success(client):
    created = client.post("/tasks", json=make_payload()).get_json()
    response = client.patch(
        f"/tasks/{created['id']}/status",
        json={"status": "completed"},
    )
    assert response.status_code == 200
    assert response.get_json()["status"] == "completed"


def test_update_status_rejects_invalid_status(client):
    created = client.post("/tasks", json=make_payload()).get_json()
    response = client.patch(
        f"/tasks/{created['id']}/status",
        json={"status": "banana"},
    )
    assert response.status_code == 400


def test_update_status_not_found(client):
    response = client.patch("/tasks/9999/status", json={"status": "completed"})
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------


def test_delete_task(client):
    created = client.post("/tasks", json=make_payload()).get_json()
    response = client.delete(f"/tasks/{created['id']}")
    assert response.status_code == 204
    # Confirm it is gone
    follow_up = client.get(f"/tasks/{created['id']}")
    assert follow_up.status_code == 404


def test_delete_task_not_found(client):
    response = client.delete("/tasks/9999")
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
