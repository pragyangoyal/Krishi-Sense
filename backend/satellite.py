"""Read bounded Sentinel-2 Collection 1 raster windows for a saved polygon."""

from contextlib import ExitStack
from datetime import UTC, date, datetime, timedelta
from threading import BoundedSemaphore

import httpx
import numpy as np
import rasterio
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import transform_geom
from rasterio.windows import from_bounds
from shapely.geometry import Polygon, mapping, shape

from .auth import Owner
from .database import DB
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


def summarize(red, nir, scl, inside):
    valid = (
        inside & np.isin(scl, [4, 5, 6]) & (red >= 0) & (nir >= 0) & ((nir + red) > 0)
    )
    count = int(valid.sum())
    total = int(inside.sum())
    return {
        "ndvi": float(((nir[valid] - red[valid]) / (nir[valid] + red[valid])).mean())
        if count
        else None,
        "clear_pixels": count,
        "total_pixels": total,
        "clear_pct": 100 * count / total if total else 0,
    }


def observation(boundary, end):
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
        return dict(
            source="Copernicus Sentinel-2 L2A · Earth Search",
            scene_id=scene["id"],
            acquired_at=scene["properties"]["datetime"],
            cloud_pct=scene["properties"].get("eo:cloud_cover"),
            **summarize(**values, inside=inside),
        )


@router.get("/{farm_id}/zones/{zone_index}/ndvi", response_model=Observation)
def ndvi(
    farm_id: FarmID,
    zone_index: int,
    user: Owner,
    db: DB,
    end_date: date | None = None,
):
    farm = owned_farm(farm_id, user, db)
    if not 0 <= zone_index < len(farm.zones):
        raise HTTPException(404, "Zone not found.")
    boundary = farm.zones[zone_index].boundary
    if not boundary:
        raise HTTPException(422, "Draw and save a zone boundary first.")
    end = end_date or datetime.now(UTC).date()
    if end > datetime.now(UTC).date() or end.year < 2015:
        raise HTTPException(422, "Choose a date from 2015 through today.")
    if not slots.acquire(blocking=False):
        raise HTTPException(429, "Satellite reader busy. Try again shortly.")
    try:
        return observation(boundary, end)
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
