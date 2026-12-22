import numpy as np
from rasterio.io import MemoryFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.database import SatelliteObservation
from backend.satellite import map_png
from backend.tests.test_accounts_farms import FARM, SQUARE, ZONE, register


def test_ndvi_palette_and_mask():
    pixels = np.array([[-0.5, 0.7], [np.nan, np.nan]])
    inside = np.array([[True, True], [True, False]])
    with MemoryFile(map_png(pixels, inside)) as file, file.open() as raster:
        rgb = raster.read().transpose(1, 2, 0)
    assert rgb.tolist() == [
        [[163, 73, 54, 255], [36, 119, 73, 255]],
        [[160, 168, 164, 255], [0, 0, 0, 0]],
    ]


def test_save_and_read_by_footprint(client, monkeypatch):
    def scene(_boundary, end, *, render_map):
        assert render_map
        return {
            "source": "Fixture",
            "scene_id": str(end),
            "acquired_at": f"{end}T12:00:00Z",
            "cloud_pct": 0,
            "ndvi": 0.5,
            "clear_pixels": 1,
            "total_pixels": 1,
            "clear_pct": 100,
            "pixel_size_m": 10,
            "crs": "EPSG:32643",
            "transform": [10, 0, 500000, 0, -10, 3500000],
        }, b"fixture-png"

    monkeypatch.setattr("backend.satellite.observation", scene)
    register(client)
    farm = {**FARM, "zones": [{**ZONE, "boundary": SQUARE}]}
    farm_id = client.post("/api/farms", json=farm).json()["id"]
    url = f"/api/farms/{farm_id}"
    series = url + "/zones/0/ndvi"
    first = client.post(series + "?end_date=2025-03-27")
    assert first.status_code == 200, first.text
    saved = first.json()
    assert client.post(series + "?end_date=2025-03-27").json() == saved
    older = client.post(series + "?end_date=2025-03-20").json()
    assert client.get(series + "/history").json() == [saved, older]
    assert client.get(series + "/history?limit=1&offset=1").json() == [older]
    map_path = series + f"/history/{saved['id']}/map"
    assert client.get(map_path).content == b"fixture-png"
    assert client.get(map_path).headers["content-type"] == "image/png"
    assert client.get(map_path).headers["cache-control"] == "no-store"

    # Renaming and reversing the boundary leaves the geographic series intact.
    updated = {
        **farm,
        "zones": [{**ZONE, "name": "Renamed", "boundary": list(reversed(SQUARE))}],
    }
    assert client.put(url, json=updated).status_code == 200
    assert client.get(series + "/history").json() == [saved, older]
    shifted = {
        **farm,
        "zones": [{**ZONE, "boundary": [[x + 0.002, y] for x, y in SQUARE]}],
    }
    assert client.put(url, json=shifted).status_code == 200
    assert client.get(series + "/history").json() == []
    assert client.get(map_path).status_code == 404

    register(client, "other@example.org")
    assert client.get(series + "/history").status_code == 404
    assert client.get(map_path).status_code == 404
    assert client.post(series + "?end_date=2025-03-27").status_code == 404
    from backend.tests.test_accounts_farms import ACCOUNT

    assert client.post("/api/auth/login", json=ACCOUNT).status_code == 200
    assert client.delete(url).status_code == 204
    with Session(client.app.state.engine) as db:
        assert db.scalar(select(func.count()).select_from(SatelliteObservation)) == 0
