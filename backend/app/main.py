"""The PulseBoard API."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import delete, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import checker
from app.config import settings
from app.database import create_tables, get_session
from app.models import Check, Monitor, utc_now
from app.schemas import CheckOut, MonitorCreate, MonitorOut, VersionOut
from app.uptime import calculate_uptime

RECENT_CHECKS = 20


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Runs once: the part before "yield" at startup, the part after it at shutdown."""
    create_tables()
    checker_task = asyncio.create_task(checker.run_checker()) if settings.checker_enabled else None
    yield
    if checker_task:
        checker_task.cancel()


app = FastAPI(
    title="PulseBoard",
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

DbSession = Annotated[Session, Depends(get_session)]


def get_monitor_or_404(session: Session, monitor_id: int) -> Monitor:
    monitor = session.get(Monitor, monitor_id)
    if monitor is None:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return monitor


def load_recent_checks(session: Session, monitor_id: int, limit: int) -> list[Check]:
    """Return the latest checks, newest first."""
    query = (
        select(Check)
        .where(Check.monitor_id == monitor_id)
        .order_by(Check.checked_at.desc(), Check.id.desc())
        .limit(limit)
    )
    return list(session.scalars(query))


def describe_monitor(session: Session, monitor: Monitor) -> MonitorOut:
    """Add the status, uptime and recent checks to a monitor."""
    recent = load_recent_checks(session, monitor.id, RECENT_CHECKS)
    latest = recent[0] if recent else None

    last_24_hours = session.execute(
        select(Check.is_up).where(
            Check.monitor_id == monitor.id,
            Check.checked_at >= utc_now() - timedelta(hours=24),
        )
    ).all()

    if latest is None:
        status = "PENDING"
    else:
        status = "UP" if latest.is_up else "DOWN"

    return MonitorOut(
        id=monitor.id,
        name=monitor.name,
        url=monitor.url,
        created_at=monitor.created_at,
        status=status,
        last_response_time_ms=latest.response_time_ms if latest else None,
        uptime_24h=calculate_uptime(last_24_hours),
        recent_checks=[CheckOut.model_validate(check) for check in reversed(recent)],
    )


@app.get("/api/health")
def health(session: DbSession) -> dict[str, str]:
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise HTTPException(status_code=503, detail="Database is not reachable") from error
    return {"status": "ok"}


@app.get("/api/version")
def version() -> VersionOut:
    return VersionOut(
        version=settings.app_version,
        git_sha=settings.git_sha[:7],  # GIT_SHA may be the full 40-character SHA
        environment=settings.app_env,
    )


@app.get("/api/monitors")
def list_monitors(session: DbSession) -> list[MonitorOut]:
    monitors = session.scalars(select(Monitor).order_by(Monitor.id))
    return [describe_monitor(session, monitor) for monitor in monitors.all()]


@app.post("/api/monitors", status_code=201)
def create_monitor(data: MonitorCreate, session: DbSession) -> MonitorOut:
    monitor = Monitor(name=data.name, url=str(data.url))
    session.add(monitor)
    session.commit()
    return describe_monitor(session, monitor)


@app.delete("/api/monitors/{monitor_id}", status_code=204)
def delete_monitor(monitor_id: int, session: DbSession) -> None:
    monitor = get_monitor_or_404(session, monitor_id)
    session.execute(delete(Check).where(Check.monitor_id == monitor_id))
    session.delete(monitor)
    session.commit()


@app.post("/api/monitors/{monitor_id}/check")
async def check_now(monitor_id: int, session: DbSession) -> CheckOut:
    monitor = await asyncio.to_thread(get_monitor_or_404, session, monitor_id)
    async with checker.create_client() as client:
        check = await checker.check_monitor(client, monitor.id, monitor.url)
    if check is None:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return CheckOut.model_validate(check)


@app.get("/api/monitors/{monitor_id}/checks")
def list_checks(
    monitor_id: int,
    session: DbSession,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
) -> list[CheckOut]:
    """Return the check history, newest first."""
    get_monitor_or_404(session, monitor_id)
    checks = load_recent_checks(session, monitor_id, limit)
    return [CheckOut.model_validate(check) for check in checks]
