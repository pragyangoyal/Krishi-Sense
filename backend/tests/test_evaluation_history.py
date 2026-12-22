import datetime as dt

import httpx
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.weather import ARCHIVE_URL


def test_evaluation_uses_independent_observations(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    with TestClient(create_app()) as client:
        days = [
            {
                "date": "2023-06-01",
                "rain_mm": 0,
                "et0_mm": 5,
                "temp_c": 20,
                "irrigation_mm": 0,
                "observed_water_mm": 15,
            },
            {
                "date": "2023-06-02",
                "rain_mm": 0,
                "et0_mm": 5,
                "temp_c": 20,
                "irrigation_mm": 0,
                "observed_water_mm": 11,
            },
        ]
        response = client.post(
            "/api/evaluate",
            json={"capacity_mm": 30, "initial_water_mm": 20, "kc": 1, "days": days},
        )
        assert response.status_code == 200
        assert response.json()["mae_mm"] == 0.5
        assert response.json()["rmse_mm"] == 2**-0.5
        assert (
            client.post(
                "/api/evaluate",
                json={
                    "capacity_mm": 30,
                    "initial_water_mm": 20,
                    "kc": 1,
                    "days": [days[1], days[0]],
                },
            ).status_code
            == 422
        )


def test_historical_weather_is_dated_and_validated(monkeypatch):
    async def stub(self, url, *, params):
        assert url == ARCHIVE_URL
        assert params["start_date"] == "2025-03-01"
        dates = [
            (dt.date(2025, 3, 1) + dt.timedelta(days=i)).isoformat() for i in range(7)
        ]
        data = {
            "daily_units": {
                "rain_sum": "mm",
                "showers_sum": "mm",
                "et0_fao_evapotranspiration": "mm",
                "temperature_2m_mean": "°C",
            },
            "timezone": "Asia/Kolkata",
            "latitude": 30.9,
            "longitude": 75.85,
            "daily": {
                "time": dates,
                "rain_sum": [1] * 7,
                "showers_sum": [0] * 7,
                "et0_fao_evapotranspiration": [4] * 7,
                "temperature_2m_mean": [20] * 7,
            },
        }
        return httpx.Response(200, json=data, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx.AsyncClient, "get", stub)
    with TestClient(create_app()) as client:
        url = "/api/weather/history?latitude=30.9&longitude=75.85&start_date=2025-03-01"
        result = client.get(url)
        assert result.status_code == 200, result.text
        assert result.json()["source"] == "Open-Meteo Historical Weather"
        assert client.get(url.replace("2025-03-01", "2026-12-21")).status_code == 422
