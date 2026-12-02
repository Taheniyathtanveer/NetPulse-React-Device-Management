import sqlite3

from fastapi.testclient import TestClient

from app.main import create_app


def test_empty_analytics(tmp_path):
    with TestClient(create_app(tmp_path / "empty.db", seed=False)) as client:
        response = client.get("/analytics/devices", headers={"X-Request-ID": "analytics-test"})
    assert response.status_code == 200
    assert response.headers["x-request-id"] == "analytics-test"
    assert response.json() == {
        "total_devices": 0, "online_devices": 0, "offline_devices": 0,
        "counts_by_type": {}, "counts_by_status": {"online": 0, "offline": 0},
        "total_alerts": 0, "alerts_per_device": [], "repeated_alert_devices": [], "latest_alerts": [],
    }


def test_analytics_grouping_joins_and_latest(tmp_path):
    database_path = tmp_path / "analytics.db"
    with TestClient(create_app(database_path, seed=False)) as client:
        with sqlite3.connect(database_path) as connection:
            connection.executemany(
                "INSERT INTO devices (name, device_type, ip_address, status) VALUES (?, ?, ?, ?)",
                [("Router A", "router", "10.0.0.1", "online"), ("Router B", "router", "10.0.0.2", "offline"), ("Server", "server", "10.0.0.3", "online")],
            )
            connection.executemany(
                "INSERT INTO alerts (device_id, message, created_at) VALUES (?, ?, ?)",
                [(1, "old", "2026-01-01 10:00:00"), (1, "new", "2026-01-02 10:00:00"), (2, "single", "2026-01-03 10:00:00"), (1, "tie winner", "2026-01-02 10:00:00")],
            )
        data = client.get("/analytics/devices").json()
    assert (data["total_devices"], data["online_devices"], data["offline_devices"]) == (3, 2, 1)
    assert data["counts_by_type"] == {"router": {"online": 1, "offline": 1}, "server": {"online": 1, "offline": 0}}
    assert data["counts_by_status"] == {"online": 2, "offline": 1}
    assert data["total_alerts"] == 4
    assert [row["alert_count"] for row in data["alerts_per_device"]] == [3, 1, 0]
    assert data["repeated_alert_devices"] == [{"device_id": 1, "device_name": "Router A", "alert_count": 3}]
    assert [row["message"] for row in data["latest_alerts"]] == ["single", "tie winner"]