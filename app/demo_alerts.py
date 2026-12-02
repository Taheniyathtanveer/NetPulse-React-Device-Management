import argparse
from pathlib import Path

from app.database import DEFAULT_DATABASE_PATH, connect


DEMO_ALERTS = (
    ("netpulse-h07-demo-1", "DEMO: Interface utilization above threshold"),
    ("netpulse-h07-demo-2", "DEMO: Packet loss detected"),
    ("netpulse-h07-demo-3", "DEMO: Device response time increased"),
    ("netpulse-h07-demo-4", "DEMO: Health check reported a warning"),
)


def seed_demo_alerts(database_path: Path) -> list[dict]:
    if not database_path.is_file():
        raise FileNotFoundError(f"Database does not exist: {database_path}")
    with connect(database_path) as connection:
        device_ids = [row["id"] for row in connection.execute("SELECT id FROM devices ORDER BY id LIMIT 3")]
        if not device_ids:
            raise ValueError("At least one existing device is required to seed demo alerts.")
        assignments = (0, 0, 1, 2)
        connection.executemany(
            "INSERT INTO alerts (device_id, message, demo_key) VALUES (?, ?, ?) ON CONFLICT(demo_key) DO NOTHING",
            [(device_ids[index % len(device_ids)], message, key) for (key, message), index in zip(DEMO_ALERTS, assignments)],
        )
        placeholders = ", ".join("?" for _ in DEMO_ALERTS)
        return [dict(row) for row in connection.execute(
            f"SELECT id, device_id, message, demo_key FROM alerts WHERE demo_key IN ({placeholders}) ORDER BY id",
            [key for key, _ in DEMO_ALERTS],
        )]


def cleanup_demo_alerts(database_path: Path) -> int:
    if not database_path.is_file():
        raise FileNotFoundError(f"Database does not exist: {database_path}")
    with connect(database_path) as connection:
        placeholders = ", ".join("?" for _ in DEMO_ALERTS)
        cursor = connection.execute(
            f"DELETE FROM alerts WHERE demo_key IN ({placeholders})",
            [key for key, _ in DEMO_ALERTS],
        )
        return cursor.rowcount


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed or remove marked NetPulse Hands-on 7 demo alerts.")
    parser.add_argument("action", choices=("seed", "cleanup"))
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE_PATH)
    args = parser.parse_args()
    if args.action == "seed":
        for alert in seed_demo_alerts(args.database):
            print(f"id={alert['id']} device_id={alert['device_id']} key={alert['demo_key']} {alert['message']}")
    else:
        print(f"Removed {cleanup_demo_alerts(args.database)} demo alerts.")


if __name__ == "__main__":
    main()