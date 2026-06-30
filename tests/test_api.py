import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from main import app  # noqa: E402


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_list_tasks(client):
    resp = client.get("/api/v1/tasks")
    assert resp.status_code == 200
    assert isinstance(resp.get_json(), list)


def test_create_task(client):
    resp = client.post("/api/v1/tasks", json={"title": "Write README"})
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["title"] == "Write README"
    assert body["done"] is False


def test_create_task_missing_title(client):
    resp = client.post("/api/v1/tasks", json={})
    assert resp.status_code == 400


def test_get_update_delete_task(client):
    create_resp = client.post("/api/v1/tasks", json={"title": "Temp task"})
    task_id = create_resp.get_json()["id"]

    get_resp = client.get(f"/api/v1/tasks/{task_id}")
    assert get_resp.status_code == 200

    put_resp = client.put(f"/api/v1/tasks/{task_id}", json={"done": True})
    assert put_resp.status_code == 200
    assert put_resp.get_json()["done"] is True

    del_resp = client.delete(f"/api/v1/tasks/{task_id}")
    assert del_resp.status_code == 204

    get_after = client.get(f"/api/v1/tasks/{task_id}")
    assert get_after.status_code == 404


def test_metrics_endpoint(client):
    resp = client.get("/metrics")
    assert resp.status_code == 200
