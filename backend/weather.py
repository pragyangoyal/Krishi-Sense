"""Seven local days of forecast inputs for an illustrative water balance."""

import asyncio
import datetime as dt
from itertools import pairwise
from typing import Annotated

import httpx
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

router = APIRouter(prefix="/api", tags=["Weather"])
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HORIZON = 7
DAILY_UNITS = {
    "rain_sum": "mm",
    "showers_sum": "mm",
    "et0_fao_evapotranspiration": "mm",
    "temperature_2m_mean": "°C",
}


class Day(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    date: dt.date
    rain_mm: float = Field(strict=True, ge=0, le=3000)
    et0_mm: float = Field(strict=True, ge=0, le=100)
    temp_c: float = Field(strict=True, ge=-100, le=70)

    @field_validator("date", mode="before")
    @classmethod
    def require_calendar_date(cls, value: str) -> dt.date:
        if not isinstance(value, str):
            raise ValueError("Expected YYYY-MM-DD")  # noqa: TRY004 - Pydantic handles ValueError.
        parsed = dt.date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError("Expected YYYY-MM-DD")
        return parsed


class Week(BaseModel):
    days: list[Day] = Field(min_length=HORIZON, max_length=HORIZON)

    @field_validator("days")
    @classmethod
    def consecutive_days(cls, days: list[Day]) -> list[Day]:
        for previous, current in pairwise(days):
            if (current.date - previous.date).days != 1:
                raise ValueError("Expected consecutive days in chronological order")
        return days


class Forecast(Week):
    source: str = "Open-Meteo"
    timezone: str = Field(min_length=1)
    fetched_at: dt.datetime
    grid_latitude: float = Field(ge=-90, le=90)
    grid_longitude: float = Field(ge=-180, le=180)


class HistoricalWeek(Forecast):
    source: str = "Open-Meteo Historical Weather"


def parse_forecast(data: dict, fetched_at: dt.datetime) -> Forecast:
    """Reject stale, incomplete or mislabelled data rather than filling gaps."""
    daily = data["daily"]
    if not isinstance(daily["time"], list) or len(daily["time"]) != HORIZON:
        raise ValueError("Missing dates")
    for key, unit in DAILY_UNITS.items():
        values = daily[key]
        if data["daily_units"][key] != unit or not isinstance(values, list):
            raise ValueError("Invalid daily field")
        if len(values) != HORIZON or any(type(v) not in (float, int) for v in values):
            raise ValueError("Incomplete forecast")
    if min(daily["rain_sum"] + daily["showers_sum"]) < 0:
        raise ValueError("Negative precipitation")
    days = [
        Day(
            date=date,
            rain_mm=daily["rain_sum"][i] + daily["showers_sum"][i],
            et0_mm=daily["et0_fao_evapotranspiration"][i],
            temp_c=daily["temperature_2m_mean"][i],
        )
        for i, date in enumerate(daily["time"])
    ]
    if type(data["utc_offset_seconds"]) is not int:
        raise ValueError("Invalid timezone offset")
    local_tz = dt.timezone(dt.timedelta(seconds=data["utc_offset_seconds"]))
    if days[0].date != fetched_at.astimezone(local_tz).date():
        raise ValueError("Out of date forecast")
    return Forecast(
        timezone=data["timezone"],
        fetched_at=fetched_at,
        grid_latitude=data["latitude"],
        grid_longitude=data["longitude"],
        days=days,
    )


def parse_history(
    data: dict, fetched_at: dt.datetime, start: dt.date
) -> HistoricalWeek:
    daily = data["daily"]
    if len(daily["time"]) != HORIZON or daily["time"][0] != start.isoformat():
        raise ValueError("Wrong historical start date")
    for key, unit in DAILY_UNITS.items():
        values = daily[key]
        if data["daily_units"][key] != unit or len(values) != HORIZON:
            raise ValueError("Incomplete historical weather")
    days = [
        Day(
            date=date,
            rain_mm=daily["rain_sum"][i] + daily["showers_sum"][i],
            et0_mm=daily["et0_fao_evapotranspiration"][i],
            temp_c=daily["temperature_2m_mean"][i],
        )
        for i, date in enumerate(daily["time"])
    ]
    return HistoricalWeek(
        timezone=data["timezone"],
        fetched_at=fetched_at,
        grid_latitude=data["latitude"],
        grid_longitude=data["longitude"],
        days=days,
    )


@router.get("/weather/history")
async def history(
    latitude: Annotated[float, Query(ge=-90, le=90)],
    longitude: Annotated[float, Query(ge=-180, le=180)],
    start_date: dt.date,
) -> HistoricalWeek:
    if start_date < dt.date(1940, 1, 1) or start_date + dt.timedelta(
        days=6
    ) > dt.datetime.now(dt.UTC).date() - dt.timedelta(days=7):
        raise HTTPException(
            422, "Choose a seven-day period ending at least seven days ago."
        )
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start_date.isoformat(),
        "end_date": (start_date + dt.timedelta(days=6)).isoformat(),
        "daily": ",".join(DAILY_UNITS),
        "timezone": "auto",
    }
    try:
        async with asyncio.timeout(12), httpx.AsyncClient(timeout=8) as client:
            response = await client.get(ARCHIVE_URL, params=params)
            response.raise_for_status()
            return parse_history(response.json(), dt.datetime.now(dt.UTC), start_date)
    except (TimeoutError, httpx.TimeoutException) as exc:
        raise HTTPException(504, "Historical weather timed out.") from exc
    except (httpx.HTTPError, ValueError, TypeError, KeyError, IndexError) as exc:
        raise HTTPException(
            502, "Historical weather is unavailable or incomplete."
        ) from exc


@router.get("/weather")
async def forecast(
    response: Response,
    latitude: Annotated[float, Query(ge=-90, le=90)],
    longitude: Annotated[float, Query(ge=-180, le=180)],
) -> Forecast:
    """Fetch forecast inputs from Open-Meteo. No demo fallback."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": ",".join(DAILY_UNITS),
        "timezone": "auto",
        "forecast_days": HORIZON,
    }
    try:
        async with asyncio.timeout(10), httpx.AsyncClient(timeout=5) as client:
            result = await client.get(FORECAST_URL, params=params)
            if result.status_code in (502, 503, 504):
                await asyncio.sleep(0.5)
                result = await client.get(FORECAST_URL, params=params)
            result.raise_for_status()
    except (TimeoutError, httpx.TimeoutException) as exc:
        raise HTTPException(504, "Open-Meteo timed out. Try again later.") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Open-Meteo is unavailable. Try again later.") from exc

    try:
        data = result.json()
        report = parse_forecast(data, dt.datetime.now(dt.UTC))
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        raise HTTPException(
            502, "Open-Meteo returned incomplete or outdated data."
        ) from exc
    # Expire at local midnight even if the five-minute cache would live longer.
    local = data["utc_offset_seconds"] + int(report.fetched_at.timestamp())
    ttl = min(300, 86400 - local % 86400)
    response.headers["Cache-Control"] = f"private, max-age={ttl}"
    return report
