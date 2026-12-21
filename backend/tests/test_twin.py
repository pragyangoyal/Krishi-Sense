"""Analytic examples and invariant checks, all using synthetic inputs."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.twin import Simulation, compare, router

app = FastAPI()
app.include_router(router)
client = TestClient(app)


def inputs(**overrides):
    return {
        "area_ha": 1.5,
        "capacity_mm": 30,
        "water_mm": 0,
        "kc": 1.25,
        "dose_mm": 30,
        "delay_days": 3,
        "days": [
            {"date": f"2026-06-0{i}", "rain_mm": 0, "et0_mm": 4, "temp_c": 29}
            for i in range(1, 8)
        ],
        **overrides,
    }


def test_compare_schedules_and_baseline():
    response = client.post("/api/simulate", json=inputs())
    assert response.status_code == 200
    body = response.json()
    plans = {s["id"]: s for s in body["scenarios"]}
    assert plans["wait"]["unmet_mm"] == 35
    assert plans["now"]["water_mm"] == [25, 20, 15, 10, 5, 0, 0]
    assert plans["now"]["volume_m3"] == 450
    assert plans["tomorrow"]["daily_unmet_mm"] == [5, 0, 0, 0, 0, 0, 0]
    assert plans["custom"]["daily_irrigation_mm"] == [0, 0, 0, 30, 0, 0, 0]
    assert plans["baseline"]["daily_irrigation_mm"] == [30, 0, 0, 0, 30, 0, 0]
    assert plans["baseline"]["drainage_mm"] == 10
    assert plans["baseline"]["unmet_mm"] == 0
    assert body["recommended_id"] == "now"
    assert body["tied_ids"] == ["tomorrow"]
    assert body["model"] == "bucket-v1"


def test_rain_changes_choice_and_does_not_create_fake_savings():
    data = inputs(water_mm=5)
    assert compare(Simulation(**data)).recommended_id == "tomorrow"
    data["days"][1]["rain_mm"] = 40
    result = compare(Simulation(**data))
    assert result.recommended_id == "wait"
    assert result.scenarios[0].drainage_mm == 10
    assert result.scenarios[0].unmet_mm == 0
    assert result.scenarios[0].volume_m3 == 0


def test_zero_dose_keeps_all_scenarios_identical():
    result = compare(Simulation(**inputs(dose_mm=0)))
    assert result.recommended_id == "wait"
    assert result.tied_ids == []
    assert all(s.water_mm == [0] * 7 and s.unmet_mm == 35 for s in result.scenarios)


@pytest.mark.parametrize("storage", [0, 20.25, 30])
@pytest.mark.parametrize("dose", [0, 5.5, 100])
@pytest.mark.parametrize("rain", [0, 12.25, 130])
def test_balance_and_determinism(storage, dose, rain):
    data = inputs(water_mm=storage, dose_mm=dose)
    data["days"][3]["rain_mm"] = rain
    zone = Simulation(**data)
    result = compare(zone)
    assert result == compare(zone)
    for plan in result.scenarios:
        assert all(0 <= water <= zone.capacity_mm for water in plan.water_mm)
        assert plan.irrigation_mm == sum(plan.daily_irrigation_mm)
        assert plan.unmet_mm == sum(plan.daily_unmet_mm)
        supply = storage + rain + plan.irrigation_mm
        actual_et = 35 - plan.unmet_mm
        assert supply == pytest.approx(actual_et + plan.water_mm[-1] + plan.drainage_mm)


@pytest.mark.parametrize("invalid", [
    {"area_ha": 0}, {"capacity_mm": 0}, {"water_mm": 31}, {"delay_days": 7},
    {"days": inputs()["days"][:6]}, {"days": [inputs()["days"][0]] * 7},
    {"kc": "1"}, {"kc": True}, {"dose_mm": -1}, {"delay_days": 1.5},
])
def test_reject_bad_input(invalid):
    assert client.post("/api/simulate", json=inputs(**invalid)).status_code == 422
