"""Immutable snapshots and replayable irrigation comparisons."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .auth import Owner
from .database import DB, FarmRevision, SavedRun
from .farms import FarmID, FarmView, ZoneData, owned_farm
from .twin import Comparison, Simulation, compare
from .weather import Forecast, HistoricalWeek, Week

router = APIRouter(prefix="/api/farms", tags=["Farm records"])
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=2**31 - 1)]


class SampleWeek(Week):
    model_config = ConfigDict(extra="forbid")
    source: Literal["Sample"]


class ForecastSnapshot(Forecast):
    model_config = ConfigDict(extra="forbid")
    source: Literal["Open-Meteo"]


class HistoricalSnapshot(HistoricalWeek):
    model_config = ConfigDict(extra="forbid")
    source: Literal["Open-Meteo Historical Weather"]


class SaveInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID
    zone_index: int = Field(ge=0, lt=100)
    zone: ZoneData
    weather: SampleWeek | ForecastSnapshot | HistoricalSnapshot
    dose_mm: float = Field(ge=0, le=500)
    delay_days: int = Field(ge=0, lt=7)


class RevisionView(BaseModel):
    id: int
    created_at: str
    kind: Literal["imported", "created", "edited"]
    farm: FarmView


class RunView(BaseModel):
    id: int
    created_at: str
    revision_id: int
    zone_index: int
    zone: ZoneData
    weather: ForecastSnapshot | SampleWeek | HistoricalSnapshot
    dose_mm: float
    delay_days: int
    result: Comparison


def run_view(row):
    return dict(
        id=row.id,
        created_at=row.created_at,
        revision_id=row.revision_id,
        result=row.result,
        **row.inputs,
    )


@router.get("/{farm_id}/revisions", response_model=list[RevisionView])
def revisions(
    farm_id: FarmID, user: Owner, db: DB, limit: Limit = 20, offset: Offset = 0
):
    owned_farm(farm_id, user, db)
    rows = db.scalars(
        select(FarmRevision)
        .where(FarmRevision.farm_id == farm_id)
        .order_by(FarmRevision.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return [
        {"id": r.id, "kind": r.kind, "created_at": r.created_at, "farm": r.farm}
        for r in rows
    ]


@router.get("/{farm_id}/runs", response_model=list[RunView])
def runs(farm_id: FarmID, user: Owner, db: DB, limit: Limit = 20, offset: Offset = 0):
    owned_farm(farm_id, user, db)
    rows = db.scalars(
        select(SavedRun)
        .where(SavedRun.farm_id == farm_id)
        .order_by(SavedRun.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return [run_view(row) for row in rows]


@router.post("/{farm_id}/runs", status_code=201, response_model=RunView)
def save_run(farm_id: FarmID, data: SaveInput, user: Owner, db: DB):
    owned_farm(farm_id, user, db)
    inputs = data.model_dump(mode="json", exclude={"request_id"})
    query = select(SavedRun).where(
        SavedRun.farm_id == farm_id, SavedRun.request_id == str(data.request_id)
    )

    def existing(row):
        if row.inputs != inputs:
            raise HTTPException(
                409, "Save identifier already used for different inputs."
            )
        return run_view(row)

    if prior := db.scalar(query):
        return existing(prior)
    revision = db.scalar(
        select(FarmRevision)
        .where(FarmRevision.farm_id == farm_id)
        .order_by(FarmRevision.id.desc())
        .limit(1)
    )
    if (
        revision is None
        or data.zone_index >= len(revision.farm["zones"])
        or revision.farm["zones"][data.zone_index] != inputs["zone"]
    ):
        raise HTTPException(
            409, "The zone changed. Reload the farm and rerun the simulation."
        )
    model = Simulation(
        **data.zone.model_dump(include={"kc", "capacity_mm", "water_mm", "area_ha"}),
        days=data.weather.days,
        dose_mm=data.dose_mm,
        delay_days=data.delay_days,
    )
    row = SavedRun(
        farm_id=farm_id,
        revision_id=revision.id,
        request_id=str(data.request_id),
        inputs=inputs,
        result=compare(model).model_dump(mode="json"),
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if prior := db.scalar(query):
            return existing(prior)
        raise HTTPException(409, "Farm changed during save.") from None
    return run_view(row)
