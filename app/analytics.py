from pathlib import Path

from sqlalchemy import and_, column, create_engine, func, or_, select, table

from app.database import connect


devices = table("devices", column("id"), column("name"), column("device_type"), column("status"))
alerts = table("alerts", column("id"), column("device_id"), column("message"), column("created_at"))


def get_device_analytics(database_path: Path) -> dict:
    engine = create_engine("sqlite://", creator=lambda: connect(database_path))
    try:
        with engine.connect() as connection:
            grouped = connection.execute(
                select(devices.c.device_type, devices.c.status, func.count().label("count"))
                .where(and_(devices.c.device_type.is_not(None), or_(devices.c.status == "online", devices.c.status == "offline")))
                .group_by(devices.c.device_type, devices.c.status)
                .order_by(devices.c.device_type, devices.c.status)
            ).mappings().all()
            by_type = {}
            by_status = {"online": 0, "offline": 0}
            for row in grouped:
                counts = by_type.setdefault(row["device_type"], {"online": 0, "offline": 0})
                counts[row["status"]] = row["count"]
                by_status[row["status"]] += row["count"]

            per_device = connection.execute(
                select(devices.c.id.label("device_id"), devices.c.name.label("device_name"), func.count(alerts.c.id).label("alert_count"))
                .select_from(devices.outerjoin(alerts, devices.c.id == alerts.c.device_id))
                .group_by(devices.c.id, devices.c.name)
                .order_by(devices.c.name, devices.c.id)
            ).mappings().all()
            repeated = connection.execute(
                select(devices.c.id.label("device_id"), devices.c.name.label("device_name"), func.count(alerts.c.id).label("alert_count"))
                .select_from(devices.join(alerts, devices.c.id == alerts.c.device_id))
                .group_by(devices.c.id, devices.c.name)
                .having(func.count(alerts.c.id) > 1)
                .order_by(func.count(alerts.c.id).desc(), devices.c.name, devices.c.id)
            ).mappings().all()
            ranked = select(
                alerts.c.id, alerts.c.device_id, alerts.c.message, alerts.c.created_at,
                func.row_number().over(partition_by=alerts.c.device_id, order_by=(alerts.c.created_at.desc(), alerts.c.id.desc())).label("rank"),
            ).subquery()
            latest = connection.execute(
                select(ranked.c.id, ranked.c.device_id, devices.c.name.label("device_name"), ranked.c.message, ranked.c.created_at)
                .select_from(ranked.join(devices, ranked.c.device_id == devices.c.id))
                .where(ranked.c.rank == 1)
                .order_by(ranked.c.created_at.desc(), ranked.c.id.desc())
            ).mappings().all()
            total_alerts = connection.execute(select(func.count()).select_from(alerts)).scalar_one()
            return {
                "total_devices": sum(by_status.values()),
                "online_devices": by_status["online"],
                "offline_devices": by_status["offline"],
                "counts_by_type": by_type,
                "counts_by_status": by_status,
                "total_alerts": total_alerts,
                "alerts_per_device": [dict(row) for row in per_device],
                "repeated_alert_devices": [dict(row) for row in repeated],
                "latest_alerts": [dict(row) for row in latest],
            }
    finally:
        engine.dispose()