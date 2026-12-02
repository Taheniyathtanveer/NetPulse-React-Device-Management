import os
import sqlite3
from pathlib import Path


DEFAULT_DATABASE_PATH = Path(
    os.getenv("NETPULSE_DATABASE", Path(__file__).resolve().parent.parent / "netpulse.db")
)

SEED_DEVICES = [
    ("Chennai-Core-Router", "router", "192.168.80.1", "online"),
    ("Chennai-Edge-Router", "router", "192.168.80.10", "online"),
    ("Bengaluru-Core-Switch", "switch", "192.168.10.2", "online"),
    ("Mumbai-Distribution-Switch", "switch", "192.168.20.2", "online"),
    ("Pune-App-Server", "server", "10.20.1.15", "online"),
    ("Delhi-Database-Server", "server", "10.30.1.20", "online"),
    ("Hyderabad-Edge-Router", "router", "192.168.40.1", "online"),
    ("Kolkata-Core-Switch", "switch", "192.168.50.2", "online"),
    ("Jaipur-File-Server", "server", "10.60.1.18", "online"),
    ("Ahmedabad-Branch-Router", "router", "192.168.70.1", "online"),
    ("Kochi-Access-Switch", "switch", "192.168.90.2", "online"),
    ("Indore-Monitor-Server", "server", "10.80.1.25", "online"),
    ("Surat-Branch-Router", "router", "192.168.100.1", "offline"),
    ("Nagpur-Access-Switch", "switch", "192.168.110.2", "offline"),
    ("Lucknow-Backup-Server", "server", "10.120.1.22", "offline"),
    ("Bhopal-Edge-Router", "router", "192.168.130.1", "offline"),
]


def connect(database_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(database_path: Path, seed: bool = True) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                device_type TEXT NOT NULL CHECK (device_type IN ('router', 'switch', 'server')),
                ip_address TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL CHECK (status IN ('online', 'offline')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id INTEGER NOT NULL REFERENCES devices(id),
                message TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                demo_key TEXT UNIQUE
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS ix_alerts_device_latest ON alerts (device_id, created_at DESC, id DESC)"
        )
        if seed:
            connection.executemany(
                "INSERT OR IGNORE INTO devices (name, device_type, ip_address, status) VALUES (?, ?, ?, ?)",
                SEED_DEVICES,
            )