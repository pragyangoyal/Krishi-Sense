from typing import Annotated, Literal, Self

from fastapi import APIRouter, HTTPException, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator
from pyproj import Geod
from shapely import Polygon, STRtree
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from backend.auth import Owner
from backend.database import DB, Farm, FarmRevision, Zone

router = APIRouter(prefix="/api/farms", tags=["Farms"])
geod = Geod(ellps="WGS84")
Latitude = Annotated[float, Field(ge=-90, le=90, strict=True)]
Longitude = Annotated[float, Field(ge=-180, le=180, strict=True)]
Label = Annotated[str, Field(min_length=1, max_length=80, pattern=r"^[^\x00-\x1f]+$")]
FarmID = Annotated[int, Path(gt=0, le=2**31 - 1)]


class FarmData(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, from_attributes=True
    )
    name: Label
    latitude: Latitude
    longitude: Longitude


class ZoneData(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, from_attributes=True
    )
    name: Label
    crop: Label
    stage: Label
    soil: Label
    area_ha: float = Field(gt=0, le=1_000_000, strict=True)
    capacity_mm: float = Field(gt=0, le=5000, strict=True)
    water_mm: float = Field(ge=0, le=5000, strict=True)
    kc: float = Field(gt=0, le=3, strict=True)
    boundary: list[tuple[Longitude, Latitude]] | None = Field(
        default=None,
        min_length=3,
        max_length=500,
        description="Longitude/latitude ring. When supplied its calculated area replaces area_ha.",
    )


class FarmInput(FarmData):
    zones: list[ZoneData] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_zones(self) -> Self:
        if len({zone.name.casefold() for zone in self.zones}) != len(self.zones):
            raise ValueError("Zone names must be unique within each farm.")
        polygons = []
        for zone in self.zones:
            if zone.water_mm > zone.capacity_mm:
                raise ValueError("Available water cannot exceed soil capacity.")
            if zone.boundary is None:
                continue
            polygon = Polygon(zone.boundary)
            if not polygon.is_valid or polygon.bounds[2] - polygon.bounds[0] >= 180:
                raise ValueError(
                    "Draw a simple polygon that does not cross the date line."
                )
            area, _ = geod.geometry_area_perimeter(polygon)
            zone.area_ha = abs(area) / 10_000
            if not 0 < zone.area_ha <= 1_000_000:
                raise ValueError(
                    "Zone area must be positive and at most 1,000,000 hectares."
                )
            polygons.append(polygon)
        # Shared edges are allowed. Test only pairs with intersecting bounding boxes.
        if len(polygons) > 1:
            for i, j in STRtree(polygons).query(polygons).T:
                if i < j and polygons[i].relate_pattern(polygons[j], "T********"):
                    raise ValueError("Zone boundaries cannot overlap.")
        return self

    def zone_rows(self) -> list[Zone]:
        return [
            Zone(position=i, **zone.model_dump(mode="json"))
            for i, zone in enumerate(self.zones)
        ]


class FarmView(FarmData):
    id: int
    zones: list[ZoneData]


def record_revision(db: DB, farm: Farm, kind: Literal["created", "edited"]) -> None:
    db.flush()
    snapshot = FarmView.model_validate(farm).model_dump(mode="json")
    db.add(FarmRevision(farm_id=farm.id, kind=kind, farm=snapshot))


def owned_farm(farm_id: int, user: Owner, db: DB) -> Farm:
    farm = db.scalar(select(Farm).where(Farm.owner_id == user.id, Farm.id == farm_id))
    if farm is None:
        raise HTTPException(404, "Farm not found.")
    return farm


@router.get("", response_model=list[FarmView])
def list_farms(
    user: Owner,
    db: DB,
    offset: Annotated[int, Query(ge=0, le=2**31 - 1)] = 0,
    limit: Annotated[int, Query(gt=0, le=100)] = 100,
    before_id: Annotated[int | None, Query(gt=0)] = None,
):
    query = (
        select(Farm)
        .options(selectinload(Farm.zones))
        .where(Farm.owner_id == user.id)
        .order_by(Farm.id.desc())
        .offset(offset)
        .limit(limit)
    )
    if before_id is not None:
        query = query.where(Farm.id < before_id)
    return db.scalars(query).all()


@router.get("/{farm_id}", response_model=FarmView)
def get_farm(farm_id: FarmID, user: Owner, db: DB):
    return owned_farm(farm_id, user, db)


@router.post("", response_model=FarmView, status_code=201)
def create_farm(data: FarmInput, user: Owner, db: DB):
    farm = Farm(
        owner_id=user.id, zones=data.zone_rows(), **data.model_dump(exclude={"zones"})
    )
    db.add(farm)
    record_revision(db, farm, "created")
    db.commit()
    return farm


@router.put("/{farm_id}", response_model=FarmView)
def update_farm(farm_id: FarmID, data: FarmInput, user: Owner, db: DB):
    farm = owned_farm(farm_id, user, db)
    farm.name, farm.latitude, farm.longitude = data.name, data.latitude, data.longitude
    # A PUT replaces all ordered zones atomically. Release unique positions before reusing them.
    farm.zones.clear()
    db.flush()
    farm.zones = data.zone_rows()
    record_revision(db, farm, "edited")
    db.commit()
    return farm


@router.delete("/{farm_id}", status_code=204)
def delete_farm(farm_id: FarmID, user: Owner, db: DB) -> None:
    db.delete(owned_farm(farm_id, user, db))
    db.commit()
