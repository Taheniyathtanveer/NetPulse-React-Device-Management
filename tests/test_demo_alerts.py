import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.demo_alerts import cleanup_demo_alerts, seed_demo_alerts
from app.main import create_app


def test_seed_is_repeatable_and_cleanup_preserves_other_records(tmp_path):
    database_path = tmp_path / "demo.db"
    with TestClient(create_app(database_path, seed=False)) as client:
        with sqlite3.connect(database_path) as connection:
            connection.executemany(
                "INSERT INTO devices (name, device_type, ip_address, status) VALUES (?, ?, ?, ?)",
                [("Router", "router", "10.0.0.1", "online"), ("Switch", "switch", "10.0.0.2", "offline"), ("Server", "server", "10.0.0.3", "online")],
            )
            connection.execute("INSERT INTO alerts (device_id, message) VALUES (2, 'existing alert')")
            before_devices = connection.execute("SELECT * FROM devices ORDER BY id").fetchall()
        first = seed_demo_alerts(database_path)
        second = seed_demo_alerts(database_path)
        assert first == second
        assert len(first) == 4
        data = client.get('/analytics/devices').json()
        assert data['total_alerts'] == 5
        assert [(row['device_name'], row['alert_count']) for row in data['repeated_alert_devices']] == [('Router', 2), ('Switch', 2)]
        assert len(data['latest_alerts']) == 3
        assert cleanup_demo_alerts(database_path) == 4
        assert cleanup_demo_alerts(database_path) == 0
        with sqlite3.connect(database_path) as connection:
            assert connection.execute("SELECT * FROM devices ORDER BY id").fetchall() == before_devices
            assert connection.execute("SELECT message FROM alerts").fetchall() == [('existing alert',)]


def test_seed_requires_an_existing_device(tmp_path):
    database_path = tmp_path / "empty.db"
    with TestClient(create_app(database_path, seed=False)):
        with pytest.raises(ValueError, match="existing device"):
            seed_demo_alerts(database_path)
        with sqlite3.connect(database_path) as connection:
            assert connection.execute("SELECT COUNT(*) FROM alerts").fetchone()[0] == 0


def test_demo_commands_do_not_create_a_missing_database(tmp_path):
    database_path = tmp_path / "missing.db"
    for action in (seed_demo_alerts, cleanup_demo_alerts):
        with pytest.raises(FileNotFoundError):
            action(database_path)
    assert not database_path.exists()