"""Evaluate observed root-zone storage against the existing daily balance."""

from math import sqrt
from typing import Self

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .twin import daily_balance
from .weather import Day

router = APIRouter(prefix="/api", tags=["Model evaluation"])


class EvaluationDay(Day):
    irrigation_mm: float = Field(ge=0, le=500)
    observed_water_mm: float | None = Field(default=None, ge=0, le=5000)


class EvaluationInput(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    capacity_mm: float = Field(gt=0, le=5000)
    initial_water_mm: float = Field(ge=0, le=5000)
    kc: float = Field(gt=0, le=3)
    days: list[EvaluationDay] = Field(min_length=2, max_length=366)

    @model_validator(mode="after")
    def check(self) -> Self:
        if self.initial_water_mm > self.capacity_mm:
            raise ValueError("Initial storage exceeds capacity")
        for i, day in enumerate(self.days):
            if (
                day.observed_water_mm is not None
                and day.observed_water_mm > self.capacity_mm
            ):
                raise ValueError("Observed storage exceeds capacity")
            if i and (day.date - self.days[i - 1].date).days != 1:
                raise ValueError("Dates must be consecutive")
        return self


class EvaluationRow(BaseModel):
    date: str
    predicted_water_mm: float
    observed_water_mm: float | None
    error_mm: float | None


class EvaluationResult(BaseModel):
    model: str = "bucket-v1"
    measured_days: int
    mae_mm: float | None
    rmse_mm: float | None
    mean_error_mm: float | None
    rows: list[EvaluationRow]


@router.post("/evaluate")
def evaluate(data: EvaluationInput) -> EvaluationResult:
    water = data.initial_water_mm
    rows = []
    errors = []
    for day in data.days:
        water, _, _ = daily_balance(
            water,
            data.capacity_mm,
            day.rain_mm,
            day.irrigation_mm,
            day.et0_mm * data.kc,
        )
        error = (
            water - day.observed_water_mm if day.observed_water_mm is not None else None
        )
        if error is not None:
            errors.append(error)
        rows.append(
            EvaluationRow(
                date=day.date.isoformat(),
                predicted_water_mm=water,
                observed_water_mm=day.observed_water_mm,
                error_mm=error,
            )
        )
    count = len(errors)
    return EvaluationResult(
        measured_days=count,
        mae_mm=sum(map(abs, errors)) / count if count else None,
        rmse_mm=sqrt(sum(e * e for e in errors) / count) if count else None,
        mean_error_mm=sum(errors) / count if count else None,
        rows=rows,
    )
