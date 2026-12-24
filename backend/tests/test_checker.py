import asyncio
from datetime import timedelta

import httpx
from sqlalchemy import select

from app import checker
from app.checker import CheckResult
from app.database import SessionLocal
from app.models import Check, Monitor, utc_now


def check_with(answer) -> CheckResult:
    """Run check_url against a fake website."""

    async def run() -> CheckResult:
        async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as client:
            return await checker.check_url(client, "https://example.com")

    return asyncio.run(run())


def test_2xx_and_3xx_are_up():
    for status_code in (200, 204, 301, 399):
        result = check_with(lambda request, code=status_code: httpx.Response(code))

        assert result.is_up is True
        assert result.status_code == status_code
        assert result.response_time_ms is not None


def test_4xx_and_5xx_are_down():
    for status_code in (400, 404, 500, 503):
        result = check_with(lambda request, code=status_code: httpx.Response(code))

        assert result.is_up is False
        assert result.status_code == status_code


def test_slow_site_is_down(monkeypatch):
    monkeypatch.setattr(checker, "TIMEOUT_SECONDS", 0.05)

    async def answer_too_late(request):
        await asyncio.sleep(5)
        return httpx.Response(200)

    assert check_with(answer_too_late) == CheckResult(
        is_up=False, status_code=None, response_time_ms=None
    )


def test_only_checks_older_than_7_days_are_deleted(database):
    recent = utc_now() - timedelta(days=6, hours=23)
    old = utc_now() - timedelta(days=7, hours=1)
    with SessionLocal() as session:
        monitor = Monitor(name="Example", url="https://example.com/")
        session.add(monitor)
        session.flush()
        for checked_at, status_code in ((recent, 200), (old, 500)):
            session.add(
                Check(
                    monitor_id=monitor.id,
                    checked_at=checked_at,
                    is_up=status_code == 200,
                    status_code=status_code,
                )
            )
        session.commit()

    checker.delete_old_checks()

    with SessionLocal() as session:
        assert session.scalars(select(Check.status_code)).all() == [200]
