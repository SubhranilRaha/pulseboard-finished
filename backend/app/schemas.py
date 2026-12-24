"""The JSON that the API accepts and returns."""

from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, HttpUrl, StringConstraints


def add_utc(value: datetime) -> datetime:
    """SQLite forgets the time zone. All our times are UTC, so put it back."""
    return value if value.tzinfo else value.replace(tzinfo=UTC)


UtcDatetime = Annotated[datetime, AfterValidator(add_utc)]
MonitorName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class MonitorCreate(BaseModel):
    name: MonitorName
    url: HttpUrl  # accepts only http:// and https://


class CheckOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    checked_at: UtcDatetime
    is_up: bool
    status_code: int | None
    response_time_ms: int | None


class MonitorOut(BaseModel):
    id: int
    name: str
    url: str
    created_at: UtcDatetime
    status: Literal["UP", "DOWN", "PENDING"]
    last_response_time_ms: int | None
    uptime_24h: float | None
    recent_checks: list[CheckOut]  # oldest first


class VersionOut(BaseModel):
    version: str
    git_sha: str
    environment: str
