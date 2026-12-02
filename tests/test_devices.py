import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path: Path):
    database_path = tmp_path / "test.db"
    application = create_app(database_path, seed=False)
    with TestClient(application) as test_client:
        test_client.database_path = database_path
        yield test_client


def add_device(client: TestClient, name: str, device_type: str, ip_address: str):
    return client.post(
        "/devices",
        json={"name": name, "device_type": device_type, "ip_address": ip_address},
    )


def test_registration_persists_and_returns_request_id(client: TestClient):
    response = add_device(client, "Chennai-Edge-Router", "router", "192.168.80.10")

    assert response.status_code == 201
    assert response.headers["x-request-id"]
    assert response.json()["id"] == 1
    assert response.json()["status"] == "online"
    assert client.get("/devices").json()[0]["name"] == "Chennai-Edge-Router"


def test_registration_duplicate_name_or_ip_returns_conflict(client: TestClient):
    add_device(client, "Edge-Router", "router", "192.168.1.1")

    duplicate_name = add_device(client, "edge-router", "switch", "192.168.1.2")
    duplicate_ip = add_device(client, "Other-Device", "server", "192.168.1.1")

    assert duplicate_name.status_code == 409
    assert duplicate_ip.status_code == 409
    assert "already exists" in duplicate_name.json()["detail"]


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "A", "device_type": "router", "ip_address": "192.168.1.1"},
        {"name": "Valid Name", "device_type": "firewall", "ip_address": "192.168.1.1"},
        {"name": "Valid Name", "device_type": "router", "ip_address": "not-an-ip"},
        {"name": "Valid Name", "device_type": "router"},
    ],
)
def test_registration_validation_returns_422(client: TestClient, payload: dict):
    assert client.post("/devices", json=payload).status_code == 422


def test_search_status_type_and_combined_filters(client: TestClient):
    add_device(client, "Chennai-Core-Router", "router", "192.168.2.1")
    add_device(client, "Chennai-Backup-Router", "router", "192.168.2.2")
    add_device(client, "Chennai-App-Server", "server", "10.0.0.1")
    add_device(client, "Delhi-Core-Router", "router", "192.168.3.1")
    with sqlite3.connect(client.database_path) as connection:
        connection.execute("UPDATE devices SET status = 'offline' WHERE name = ?", ("Chennai-Backup-Router",))

    assert len(client.get("/devices?search=Chennai").json()) == 3
    assert len(client.get("/devices?status=offline").json()) == 1
    assert len(client.get("/devices?device_type=router").json()) == 3
    combined = client.get("/devices?search=Chennai&status=offline&device_type=router")
    assert [row["name"] for row in combined.json()] == ["Chennai-Backup-Router"]
    assert client.get("/devices?search=NoSuchDevice").json() == []


def test_search_supports_ip_and_pagination_order_is_stable(client: TestClient):
    add_device(client, "Router-B", "router", "10.0.0.2")
    add_device(client, "Router-A", "router", "10.0.0.1")

    assert client.get("/devices?search=10.0.0.2").json()[0]["name"] == "Router-B"
    assert [row["name"] for row in client.get("/devices?limit=1&offset=0").json()] == ["Router-A"]


def test_request_id_is_preserved(client: TestClient):
    response = client.get("/health", headers={"X-Request-ID": "lab-request-42"})

    assert response.headers["x-request-id"] == "lab-request-42"