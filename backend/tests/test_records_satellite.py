import sqlite3
from uuid import uuid4

import numpy as np
from alembic import command
from alembic.config import Config

from backend.satellite import summarize
from backend.tests.test_accounts_farms import ACCOUNT, FARM, ZONE, register


def test_saved_comparison_and_access(client):
    register(client)
    farm = client.post("/api/farms", json=FARM).json()
    path = f"/api/farms/{farm['id']}"
    days = [
        {"date": f"2025-03-{i:02}", "rain_mm": 0, "et0_mm": 4, "temp_c": 20}
        for i in range(1, 8)
    ]
    payload = {
        "request_id": str(uuid4()),
        "zone_index": 0,
        "zone": farm["zones"][0],
        "weather": {"source": "Sample", "days": days},
        "dose_mm": 11,
        "delay_days": 3,
    }
    saved = client.post(path + "/runs", json=payload)
    assert saved.status_code == 201, saved.text
    original = saved.json()
    assert (
        client.put(path, json={**FARM, "zones": [{**ZONE, "water_mm": 0}]}).status_code
        == 200
    )
    assert client.post(path + "/runs", json=payload).json() == original
    assert (
        client.post(
            path + "/runs", json={**payload, "request_id": str(uuid4())}
        ).status_code
        == 409
    )
    assert client.get(path + "/runs").json() == [original]
    assert original["zone"]["water_mm"] == 45
    assert (
        original["result"]
        == client.post(
            "/api/simulate",
            json={
                **{k: ZONE[k] for k in ("area_ha", "capacity_mm", "water_mm", "kc")},
                "days": days,
                "dose_mm": 11,
                "delay_days": 3,
            },
        ).json()
    )
    snapshots = client.get(path + "/revisions").json()
    assert [r["kind"] for r in snapshots] == ["edited", "created"]
    assert snapshots[1]["id"] == original["revision_id"]
    assert client.get(path + "/zones/0/ndvi").status_code == 422
    register(client, "second@example.org")
    for route in ("/runs", "/revisions", "/zones/0/ndvi"):
        assert client.get(path + route).status_code == 404
    assert client.post(path + "/runs", json=payload).status_code == 404
    client.post("/api/auth/login", json=ACCOUNT)
    assert client.delete(path).status_code == 204
    assert client.get(path + "/runs").status_code == 404


def test_migrate_existing_farm(tmp_path, monkeypatch):
    file = tmp_path / "existing.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{file.as_posix()}")
    cfg = Config("backend/alembic.ini")
    command.upgrade(cfg, "d10cf6750d04")
    with sqlite3.connect(file) as db:
        db.execute("INSERT INTO users VALUES (1,'example@example.org','fixture')")
        db.execute("INSERT INTO farms VALUES (9,1,'Existing',30,75)")
        db.execute("""INSERT INTO zones (farm_id,position,name,crop,stage,soil,area_ha,
                   capacity_mm,water_mm,kc,boundary) VALUES(9,0,'North','Wheat','Early','Loam',1,50,20,1,'null')""")
    command.upgrade(cfg, "head")
    with sqlite3.connect(file) as db:
        assert db.execute(
            "SELECT kind,json_extract(farm,'$.zones[0].water_mm') FROM farm_revisions"
        ).fetchone() == ("imported", 20)
    command.check(cfg)


def test_masked_ndvi():
    red = np.array([0.2, 0.1, 0.2, 0.3, np.nan])
    nir = np.array([0.6, 0.9, 0.8, 0.1, 0.5])
    scl = np.array([4, 9, 5, 4, 4])
    inside = np.array([True, True, False, True, True])
    result = summarize(red, nir, scl, inside)
    assert result["total_pixels"] == 4 and result["clear_pixels"] == 2
    assert abs(result["ndvi"]) < 1e-10
    assert summarize(red, nir, scl * 0, inside)["ndvi"] is None
