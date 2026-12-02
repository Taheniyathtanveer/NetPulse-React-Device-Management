# NetPulse

NetPulse is a local device-management dashboard built with FastAPI, SQLite, React, TypeScript, and Vite.

## Run the backend

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest tests/ -q
python -m uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive documentation is at `/docs`. The database is created as `netpulse.db` and starts with 16 sample devices. Set `NETPULSE_DATABASE` to use another SQLite file.

## Run the dashboard

In a second terminal:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Open the Vite URL, usually `http://localhost:5173`. Its `/api` proxy forwards requests to FastAPI on port 8000.

## Device API

`POST /devices` accepts JSON with required `name`, `device_type` (`router`, `switch`, or `server`), and IPv4 `ip_address`. IDs are assigned automatically; new devices start online. Duplicate names (case-insensitive) or IP addresses return HTTP 409.

`GET /devices` supports `search` (name or IP), `status` (`online` or `offline`), `device_type`, `limit`, and `offset`. Filters can be combined. Results are ordered by device name. Requests include structured log entries and an `X-Request-ID` response header.

## Analytics and demo alerts

`GET /analytics/devices` returns device totals and status counts, per-type counts, alert counts per device, devices with more than one alert, and the latest alert per device. Analytics cover all devices regardless of inventory filters.

Before seeding a local database, make a SQLite-consistent backup, for example:

```bash
python -c "import sqlite3; source=sqlite3.connect('file:netpulse.db?mode=ro', uri=True); backup=sqlite3.connect('netpulse.backup-manual.db'); source.backup(backup); backup.close(); source.close()"
```

After the application has initialized the schema and at least one device exists, run `python -m app.demo_alerts seed`. It adds four explicitly marked alerts, with two assigned to the first device; rerunning it does not duplicate them. Run `python -m app.demo_alerts cleanup` to remove only these marked alerts. Both commands honor `NETPULSE_DATABASE`, or accept `--database PATH` after the action. Existing devices and unmarked alerts are not changed.