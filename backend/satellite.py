"""Read bounded Sentinel-2 Collection 1 raster windows for a saved polygon."""

from contextlib import ExitStack
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from threading import BoundedSemaphore
from typing import Annotated

import httpx
import numpy as np
import rasterio
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel
from rasterio.features import geometry_mask, geometry_window
from rasterio.io import MemoryFile
from rasterio.warp import transform_geom
from rasterio.windows import from_bounds
from shapely.geometry import Polygon, mapping, shape
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import defer

from .auth import Owner
from .database import DB, SatelliteObservation
from .farms import FarmID, owned_farm

router = APIRouter(prefix="/api/farms", tags=["Satellite"])
SEARCH = "https://earth-search.aws.element84.com/v1/search"
ASSETS = "https://e84-earth-search-sentinel-data.s3.us-west-2.amazonaws.com/sentinel-2-c1-l2a/"
slots = BoundedSemaphore(2)


class Observation(BaseModel):
    source: str
    scene_id: str
    acquired_at: datetime
    cloud_pct: float | None
    ndvi: float | None
    clear_pixels: int
    total_pixels: int
    clear_pct: float


class SavedObservation(Observation):
    id: int
    saved_at: datetime
    pixel_size_m: float
    crs: str
    transform: list[float]


def ndvi_pixels(red, nir, scl, inside):
    valid = (
        inside & np.isin(scl, [4, 5, 6]) & (red >= 0) & (nir >= 0) & ((nir + red) > 0)
    )
    pixels = np.full(red.shape, np.nan)
    pixels[valid] = (nir[valid] - red[valid]) / (nir[valid] + red[valid])
    return pixels


def pixel_summary(pixels, inside):
    valid = np.isfinite(pixels)
    count = int(valid.sum())
    total = int(inside.sum())
    return {
        "ndvi": float(pixels[valid].mean()) if count else None,
        "clear_pixels": count,
        "total_pixels": total,
        "clear_pct": 100 * count / total if total else 0,
    }


def summarize(red, nir, scl, inside):
    return pixel_summary(ndvi_pixels(red, nir, scl, inside), inside)


def map_png(pixels, inside):
    palette = np.array(
        [
            [163, 73, 54, 255],
            [221, 150, 73, 255],
            [237, 213, 127, 255],
            [149, 190, 105, 255],
            [36, 119, 73, 255],
        ],
        dtype="uint8",
    )
    rgba = np.zeros((*inside.shape, 4), dtype="uint8")
    rgba[inside] = [160, 168, 164, 255]
    usable = np.isfinite(pixels)
    rgba[usable] = palette[np.digitize(pixels[usable], [-0.2, 0.2, 0.4, 0.6])]
    height, width = pixels.shape
    with MemoryFile(ext=".png") as image:
        with image.open(
            driver="PNG", width=width, height=height, count=4, dtype="uint8"
        ) as raster:
            raster.write(rgba.transpose(2, 0, 1))
        return image.read()


def observation(boundary, end, *, render_map=False):
    polygon = Polygon(boundary)
    start = end - timedelta(days=29)
    res = httpx.get(
        SEARCH,
        params={
            "collections": "sentinel-2-c1-l2a",
            "bbox": ",".join(map(str, polygon.bounds)),
            "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
            "sortby": "-properties.datetime",
            "limit": 20,
        },
        timeout=12,
    )
    res.raise_for_status()
    scene = next(
        (s for s in res.json()["features"] if shape(s["geometry"]).covers(polygon)),
        None,
    )
    if scene is None:
        raise HTTPException(
            404,
            "No covering scene found among the latest 20 matches in this 30-day window.",
        )
    with (
        rasterio.Env(
            GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
            GDAL_HTTP_TIMEOUT="8",
            GDAL_HTTP_CONNECTTIMEOUT="4",
            CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
        ),
        ExitStack() as stack,
    ):
        bands = {}
        for name in ("red", "nir", "scl"):
            asset = scene["assets"][name]
            url = asset["href"]
            if not url.startswith(ASSETS) or not url.endswith(".tif"):
                raise ValueError("Unexpected raster location")
            bands[name] = stack.enter_context(rasterio.open(url))
        red = bands["red"]
        geom = transform_geom("EPSG:4326", red.crs, mapping(polygon))
        win = geometry_window(red, [geom])
        if win.width * win.height > 1_000_000:
            raise HTTPException(422, "Zone extent exceeds the one-million-pixel limit.")
        dims = int(win.height), int(win.width)
        inside = geometry_mask(
            [geom], out_shape=dims, transform=red.window_transform(win), invert=True
        )
        values = {}
        for name, src in bands.items():
            if src.crs != red.crs:
                raise ValueError("Unexpected projection")
            w = from_bounds(*red.window_bounds(win), transform=src.transform)
            raw = src.read(1, window=w, out_shape=dims, masked=True)
            if name == "scl":
                values[name] = raw.filled(0)
            else:
                meta = scene["assets"][name]["raster:bands"][0]
                values[name] = raw.astype(float).filled(np.nan) * meta[
                    "scale"
                ] + meta.get("offset", 0)
        pixels = ndvi_pixels(**values, inside=inside)
        summary = dict(
            source="Copernicus Sentinel-2 L2A · Earth Search",
            scene_id=scene["id"],
            acquired_at=scene["properties"]["datetime"],
            cloud_pct=scene["properties"].get("eo:cloud_cover"),
            **pixel_summary(pixels, inside),
        )
        if not render_map:
            return summary
        transform = red.window_transform(win)
        summary.update(
            pixel_size_m=abs(transform.a),
            crs=red.crs.to_string(),
            transform=list(transform)[:6],
        )
        return summary, map_png(pixels, inside)


def zone_boundary(farm_id, zone_index, user, db):
    farm = owned_farm(farm_id, user, db)
    if not 0 <= zone_index < len(farm.zones):
        raise HTTPException(404, "Zone not found.")
    boundary = farm.zones[zone_index].boundary
    if not boundary:
        raise HTTPException(422, "Draw and save a zone boundary first.")
    return boundary


def retrieve(boundary, end_date, *, render_map=False):
    end = end_date or datetime.now(UTC).date()
    if end > datetime.now(UTC).date() or end.year < 2015:
        raise HTTPException(422, "Choose a date from 2015 through today.")
    if not slots.acquire(blocking=False):
        raise HTTPException(429, "Satellite reader busy. Try again shortly.")
    try:
        return observation(boundary, end, render_map=render_map)
    except httpx.TimeoutException as exc:
        raise HTTPException(504, "Satellite catalogue timed out.") from exc
    except (
        httpx.HTTPError,
        rasterio.errors.RasterioError,
        OSError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
    ) as exc:
        raise HTTPException(
            502, "Satellite imagery unavailable or incomplete. Try another date."
        ) from exc
    finally:
        slots.release()


def series_query(farm_id, boundary):
    # Zone rows are replaced on edit, so key the series by its normalized footprint.
    footprint = sha256(Polygon(boundary).normalize().wkb).hexdigest()
    query = select(SatelliteObservation).where(
        SatelliteObservation.farm_id == farm_id,
        SatelliteObservation.footprint == footprint,
    )
    return footprint, query


def saved_view(row):
    return {"id": row.id, "saved_at": row.saved_at, **row.observation}


@router.get("/{farm_id}/zones/{zone_index}/ndvi", response_model=Observation)
def ndvi(
    farm_id: FarmID, zone_index: int, user: Owner, db: DB, end_date: date | None = None
):
    return retrieve(zone_boundary(farm_id, zone_index, user, db), end_date)


@router.post("/{farm_id}/zones/{zone_index}/ndvi", response_model=SavedObservation)
def save_ndvi(
    farm_id: FarmID, zone_index: int, user: Owner, db: DB, end_date: date | None = None
):
    boundary = zone_boundary(farm_id, zone_index, user, db)
    original_footprint, query = series_query(farm_id, boundary)
    # Do not hold a database transaction open while reading remote rasters.
    db.rollback()
    metadata, image = retrieve(boundary, end_date, render_map=True)
    footprint, _ = series_query(farm_id, zone_boundary(farm_id, zone_index, user, db))
    if footprint != original_footprint:
        raise HTTPException(
            409, "The zone boundary changed during lookup. Reload and try again."
        )
    scene_query = query.where(
        SatelliteObservation.scene_id == metadata["scene_id"]
    ).options(defer(SatelliteObservation.map_png))
    if existing := db.scalar(scene_query):
        return saved_view(existing)
    acquired = Observation.model_validate(metadata).acquired_at.astimezone(UTC)
    row = SatelliteObservation(
        farm_id=farm_id,
        footprint=footprint,
        scene_id=metadata["scene_id"],
        acquired_at=acquired.isoformat(timespec="microseconds"),
        observation=metadata,
        map_png=image,
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if existing := db.scalar(scene_query):
            return saved_view(existing)
        raise
    return saved_view(row)


@router.get(
    "/{farm_id}/zones/{zone_index}/ndvi/history", response_model=list[SavedObservation]
)
def ndvi_history(
    farm_id: FarmID,
    zone_index: int,
    user: Owner,
    db: DB,
    limit: Annotated[int, Query(ge=1, le=100)] = 31,
    offset: Annotated[int, Query(ge=0, le=2**31 - 1)] = 0,
):
    _, query = series_query(farm_id, zone_boundary(farm_id, zone_index, user, db))
    rows = db.scalars(
        query.options(defer(SatelliteObservation.map_png))
        .order_by(
            SatelliteObservation.acquired_at.desc(), SatelliteObservation.id.desc()
        )
        .offset(offset)
        .limit(limit)
    )
    return [saved_view(row) for row in rows]


@router.get(
    "/{farm_id}/zones/{zone_index}/ndvi/history/{observation_id}/map",
    responses={200: {"content": {"image/png": {}}}},
    response_class=Response,
)
def ndvi_map(
    farm_id: FarmID, zone_index: int, observation_id: int, user: Owner, db: DB
):
    _, query = series_query(farm_id, zone_boundary(farm_id, zone_index, user, db))
    data = db.scalar(
        query.with_only_columns(SatelliteObservation.map_png).where(
            SatelliteObservation.id == observation_id
        )
    )
    if data is None:
        raise HTTPException(404, "Observation not found for this zone.")
    return Response(data, media_type="image/png")
