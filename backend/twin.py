"""Deterministic, uncalibrated root-zone bucket. See docs/MODEL.md."""

from typing import Literal, Self

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .weather import HORIZON, Week

router = APIRouter(prefix="/api", tags=["Digital twin"])
Action = Literal["wait", "now", "tomorrow", "custom", "baseline"]


class Simulation(Week):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    area_ha: float = Field(gt=0, le=1_000_000)
    capacity_mm: float = Field(gt=0, le=5000)
    water_mm: float = Field(ge=0, le=5000)
    kc: float = Field(gt=0, le=3)
    dose_mm: float = Field(ge=0, le=500)
    delay_days: int = Field(ge=0, lt=HORIZON)

    @model_validator(mode="after")
    def check_storage(self) -> Self:
        if self.water_mm > self.capacity_mm:
            raise ValueError("Initial water exceeds root-zone capacity")
        return self


class Scenario(BaseModel):
    id: Action
    water_mm: list[float]  # Closing storage for each day
    daily_irrigation_mm: list[float]
    daily_unmet_mm: list[float]
    irrigation_mm: float
    volume_m3: float
    drainage_mm: float
    unmet_mm: float

    def score(self) -> tuple[float, float, float]:
        # Treat numerical noise as a tie when ranking.
        return round(self.unmet_mm, 6), self.irrigation_mm, round(self.drainage_mm, 6)


class Comparison(BaseModel):
    model: str = "bucket-v1"
    scenarios: list[Scenario]
    recommended_id: Action
    tied_ids: list[Action]
    explanation: str


def project(zone: Simulation, action: Action) -> Scenario:
    storage = zone.water_mm
    scheduled = {"now": 0, "tomorrow": 1, "custom": zone.delay_days}.get(action)
    closing, doses, deficits = [], [], []
    drainage = 0.0
    for i, day in enumerate(zone.days):
        below_threshold = storage < zone.capacity_mm / 2
        apply = i == scheduled or (action == "baseline" and below_threshold)
        dose = zone.dose_mm if apply else 0.0

        storage, drained, unmet = daily_balance(
            storage, zone.capacity_mm, day.rain_mm, dose, day.et0_mm * zone.kc
        )
        drainage += drained

        closing.append(storage)
        doses.append(dose)
        deficits.append(unmet)

    return Scenario(
        id=action,
        water_mm=closing,
        daily_irrigation_mm=doses,
        daily_unmet_mm=deficits,
        irrigation_mm=sum(doses),
        volume_m3=10 * zone.area_ha * sum(doses),
        drainage_mm=drainage,
        unmet_mm=sum(deficits),
    )


def daily_balance(
    storage: float, capacity: float, rain: float, irrigation: float, demand: float
) -> tuple[float, float, float]:
    supply = storage + rain + irrigation
    drained = max(0.0, supply - capacity)
    available = min(capacity, supply)
    used = min(demand, available)
    return available - used, drained, demand - used


@router.post("/simulate")
def compare(zone: Simulation) -> Comparison:
    """Compare four candidate schedules and an unranked threshold baseline."""
    actions: list[Action] = ["wait", "now", "tomorrow", "custom"]
    candidates = [project(zone, action) for action in actions]
    best = min(candidates, key=Scenario.score)
    ties = [
        s.id
        for s in candidates
        if s.daily_irrigation_mm != best.daily_irrigation_mm
        and s.score() == best.score()
    ]
    wait = candidates[0]
    rain = sum(d.rain_mm for d in zone.days)
    if best.id == "wait":
        reason = (
            f"With {zone.water_mm:.1f} mm in storage and {rain:.1f} mm of rain, "
            f"waiting leaves {wait.unmet_mm:.1f} mm of unmet demand. "
            "No tested single dose reduces it."
        )
    else:
        day = best.daily_irrigation_mm.index(zone.dose_mm)
        reason = (
            f"In this model, {zone.dose_mm:g} mm on {zone.days[day].date} "
            f"cuts unmet demand from {wait.unmet_mm:.1f} to {best.unmet_mm:.1f} mm "
            f"with {rain:.1f} mm of rain."
        )
    if ties:
        reason += " Multiple schedules tie."
    return Comparison(
        scenarios=[*candidates, project(zone, "baseline")],
        recommended_id=best.id,
        tied_ids=ties,
        explanation=reason,
    )
