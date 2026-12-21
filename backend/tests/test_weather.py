"""Synthetic provider fixtures only. These tests never contact Open-Meteo."""

import datetime as dt

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.weather import FORECAST_URL, parse_forecast, router

app = FastAPI()
app.include_router(router)
client = TestClient(app)
path = "/api/weather?latitude=30.9&longitude=75.85"


def sample(today):
    return {
        "daily_units": {
            "rain_sum": "mm", "showers_sum": "mm",
            "et0_fao_evapotranspiration": "mm", "temperature_2m_mean": "°C",
        },
        "timezone": "Asia/Kolkata", "utc_offset_seconds": 19800,
        "latitude": 30.89, "longitude": 75.83,
        "daily": {
            "time": [(today + dt.timedelta(days=i)).isoformat() for i in range(7)],
            "rain_sum": [2] * 7, "showers_sum": [0.5] * 7,
            "temperature_2m_mean": [25] * 7, "et0_fao_evapotranspiration": [4] * 7,
        },
    }


def test_accept_local_day_across_utc_midnight():
    now = dt.datetime(2026, 2, 1, 20, tzinfo=dt.UTC)
    result = parse_forecast(sample(dt.date(2026, 2, 2)), now)
    assert result.days[0].rain_mm == 2.5
    assert result.days[0].date == dt.date(2026, 2, 2)
    assert result.fetched_at == now
    assert result.grid_latitude == 30.89


def test_transient_error_then_success(monkeypatch):
    calls = []

    async def stub(self, url, *, params):
        calls.append(params)
        assert url == FORECAST_URL
        assert params["latitude"] == 30.9
        assert params["timezone"] == "auto"
        request = httpx.Request("GET", url)
        if len(calls) == 1:
            return httpx.Response(503, request=request)
        today = (dt.datetime.now(dt.UTC) + dt.timedelta(seconds=19800)).date()
        return httpx.Response(200, request=request, json=sample(today))

    monkeypatch.setattr(httpx.AsyncClient, "get", stub)
    response = client.get(path)
    assert response.status_code == 200
    assert response.json()["source"] == "Open-Meteo"
    assert len(response.json()["days"]) == 7
    assert "private" in response.headers["cache-control"]
    assert len(calls) == 2


@pytest.mark.parametrize("fault", ["gap", "null", "units", "stale", "order", "overload", "timeout"])
def test_failed_forecast_never_returns_demo_data(monkeypatch, fault):
    async def stub(self, url, *, params):
        request = httpx.Request("GET", url)
        today = (dt.datetime.now(dt.UTC) + dt.timedelta(seconds=19800)).date()
        data = sample(today)
        if fault == "gap":
            data["daily"]["rain_sum"].pop()
        elif fault == "null":
            data["daily"]["showers_sum"][2] = None
        elif fault == "units":
            data["daily_units"]["rain_sum"] = "in"
        elif fault == "stale":
            data = sample(today - dt.timedelta(days=1))
        elif fault == "order":
            data["daily"]["time"][1] = today.isoformat()
        elif fault == "overload":
            return httpx.Response(429, request=request)
        elif fault == "timeout":
            raise httpx.ReadTimeout("simulated")
        return httpx.Response(200, request=request, json=data)

    monkeypatch.setattr(httpx.AsyncClient, "get", stub)
    response = client.get(path)
    assert response.status_code == (504 if fault == "timeout" else 502)
    assert "days" not in response.json()


def test_invalid_coordinates():
    assert client.get("/api/weather?latitude=91&longitude=181").status_code == 422
