import json
import logging
import sqlite3
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from app.analytics import get_device_analytics
from app.database import DEFAULT_DATABASE_PATH, connect, initialize_database
from app.schemas import DeviceCreate, DeviceRead


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "level": record.levelname.lower(),
            "message": record.getMessage(),
        }
        payload.update(getattr(record, "context", {}))
        return json.dumps(payload)


logger = logging.getLogger("netpulse")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)


def create_app(database_path: Path = DEFAULT_DATABASE_PATH, seed: bool = True) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI):
        initialize_database(database_path, seed=seed)
        yield

    application = FastAPI(title="NetPulse Device API", version="1.0.0", lifespan=lifespan)
    application.state.database_path = database_path
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "http_request",
            extra={
                "context": {
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                }
            },
        )
        return response

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/analytics/devices")
    def device_analytics(request: Request) -> dict:
        return get_device_analytics(request.app.state.database_path)

    @application.post("/devices", response_model=DeviceRead, status_code=201)
    def create_device(payload: DeviceCreate, request: Request) -> DeviceRead:
        try:
            with connect(request.app.state.database_path) as connection:
                cursor = connection.execute(
                    "INSERT INTO devices (name, device_type, ip_address, status) VALUES (?, ?, ?, 'online')",
                    (payload.name, payload.device_type, str(payload.ip_address)),
                )
                row = connection.execute(
                    "SELECT * FROM devices WHERE id = ?", (cursor.lastrowid,)
                ).fetchone()
        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=409,
                detail="A device with this name or IP address already exists.",
            ) from error
        return DeviceRead(**dict(row))

    @application.get("/devices", response_model=list[DeviceRead])
    def list_devices(
        request: Request,
        search: str | None = Query(default=None, max_length=100),
        status: Literal["online", "offline"] | None = None,
        device_type: Literal["router", "switch", "server"] | None = None,
        limit: int = Query(default=100, ge=1, le=500),
        offset: int = Query(default=0, ge=0),
    ) -> list[DeviceRead]:
        conditions: list[str] = []
        parameters: list[object] = []
        if search and search.strip():
            pattern = f"%{search.strip().lower()}%"
            conditions.append("(lower(name) LIKE ? OR lower(ip_address) LIKE ?)")
            parameters.extend([pattern, pattern])
        if status:
            conditions.append("status = ?")
            parameters.append(status)
        if device_type:
            conditions.append("device_type = ?")
            parameters.append(device_type)
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        query = (
            f"SELECT * FROM devices {where_clause} "
            "ORDER BY name COLLATE NOCASE ASC, id ASC LIMIT ? OFFSET ?"
        )
        parameters.extend([limit, offset])
        with connect(request.app.state.database_path) as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [DeviceRead(**dict(row)) for row in rows]

    return application


app = create_app()