"""Checks websites: one at a time on request, and all of them on a schedule."""

import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import timedelta

import httpx
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.database import SessionLocal
from app.models import Check, Monitor, utc_now

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 5
KEEP_CHECKS_FOR = timedelta(days=7)


@dataclass
class CheckResult:
    is_up: bool
    status_code: int | None = None
    response_time_ms: int | None = None


def create_client() -> httpx.AsyncClient:
    # Redirects are not followed: a 3xx answer already means that the site is UP.
    return httpx.AsyncClient(follow_redirects=False, headers={"User-Agent": "PulseBoard"})


async def check_url(client: httpx.AsyncClient, url: str) -> CheckResult:
    """Request a URL. 2xx and 3xx are UP, anything else is DOWN."""
    started = time.perf_counter()
    try:
        async with asyncio.timeout(TIMEOUT_SECONDS):
            # stream() returns after the headers, so large pages are not downloaded.
            async with client.stream("GET", url) as response:
                status_code = response.status_code
    except Exception as error:
        # Any failure (DNS, TLS, timeout, ...) means DOWN and must not stop other checks.
        logger.info("Check of %s failed: %r", url, error)
        return CheckResult(is_up=False)

    return CheckResult(
        is_up=200 <= status_code < 400,
        status_code=status_code,
        response_time_ms=round((time.perf_counter() - started) * 1000),
    )


def save_result(monitor_id: int, result: CheckResult) -> Check | None:
    """Store a result. Return None if the monitor was deleted during the check."""
    with SessionLocal(expire_on_commit=False) as session:
        if session.get(Monitor, monitor_id) is None:
            return None
        check = Check(
            monitor_id=monitor_id,
            is_up=result.is_up,
            status_code=result.status_code,
            response_time_ms=result.response_time_ms,
        )
        session.add(check)
        try:
            session.commit()
        except IntegrityError:
            return None
        return check


async def check_monitor(client: httpx.AsyncClient, monitor_id: int, url: str) -> Check | None:
    result = await check_url(client, url)
    # Database calls block, so they run in a thread to keep the API responsive.
    return await asyncio.to_thread(save_result, monitor_id, result)


def load_monitors() -> list[tuple[int, str]]:
    with SessionLocal() as session:
        return [(row.id, row.url) for row in session.execute(select(Monitor.id, Monitor.url))]


def delete_old_checks() -> None:
    with SessionLocal() as session:
        session.execute(delete(Check).where(Check.checked_at < utc_now() - KEEP_CHECKS_FOR))
        session.commit()


async def check_all_monitors() -> None:
    monitors = await asyncio.to_thread(load_monitors)
    async with create_client() as client:
        await asyncio.gather(*(check_monitor(client, id_, url) for id_, url in monitors))


async def run_checker() -> None:
    """Background task: check everything, clean up, sleep, repeat."""
    while True:
        try:
            await check_all_monitors()
            await asyncio.to_thread(delete_old_checks)
        except Exception:
            # For example a short database outage. Log it and try again next time.
            logger.exception("Checker round failed")
        await asyncio.sleep(settings.check_interval_seconds)
