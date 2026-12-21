"""Run the real migrations, HTTP handlers and cookie flow against temporary databases."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.auth import COOKIE
from backend.database import LoginSession, User, Zone
from backend.main import create_app

ACCOUNT = {"email": "Arun@example.org", "password": "example-only-42"}
ZONE = {
    "name": "North",
    "crop": "Wheat",
    "stage": "Mid-season",
    "soil": "Clay",
    "area_ha": 2,
    "capacity_mm": 90,
    "water_mm": 45,
    "kc": 1.1,
    "boundary": None,
}
FARM = {"name": "Sample", "latitude": 30, "longitude": 75, "zones": [ZONE]}
SQUARE = [[75, 30], [75.001, 30], [75.001, 30.001], [75, 30.001]]


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    monkeypatch.setenv("COOKIE_SECURE", "true")
    config = Config(str(Path(__file__).parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    with TestClient(create_app(), base_url="https://testserver") as c:
        yield c


def register(client, email=ACCOUNT["email"]):
    response = client.post("/api/auth/register", json={**ACCOUNT, "email": email})
    assert response.status_code == 201
    assert response.json() == {"email": email.lower()}
    return response


def test_account_lifecycle(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    paths = client.get("/openapi.json").json()["paths"]
    assert paths["/api/farms"]["get"]["security"]
    assert not paths["/api/simulate"]["post"].get("security")
    assert client.get("/api/farms").status_code == 401
    invalid = client.post("/api/auth/register", json={**ACCOUNT, "email": "invalid"})
    assert invalid.status_code == 422 and ACCOUNT["password"] not in invalid.text
    cookie = register(client).headers["set-cookie"].lower()
    assert all(
        attribute in cookie for attribute in ("httponly", "samesite=strict", "secure")
    )
    token = client.cookies[COOKIE]
    with Session(client.app.state.engine) as db:
        assert db.scalar(select(User.password_hash)).startswith("$argon2id$")
        assert db.scalar(select(LoginSession.token_hash)) != token
    assert client.post("/api/auth/register", json=ACCOUNT).status_code == 409
    assert client.get("/api/auth/me").json() == {"email": "arun@example.org"}
    assert client.post("/api/auth/logout").status_code == 204
    assert COOKIE not in client.cookies
    assert (
        client.get("/api/auth/me", headers={"Cookie": f"{COOKIE}={token}"}).status_code
        == 401
    )
    wrong = client.post("/api/auth/login", json={**ACCOUNT, "password": "incorrect"})
    assert wrong.status_code == 401
    assert client.post("/api/auth/login", json=ACCOUNT).status_code == 200
    assert client.cookies[COOKIE] != token
    with Session(client.app.state.engine) as db:
        db.scalar(select(LoginSession)).expires_at = 0
        db.commit()
    assert client.get("/api/auth/me").status_code == 401


def test_origin_and_throttle(client, monkeypatch):
    assert (
        client.get("/api/health", headers={"Host": "elsewhere.org"}).status_code == 400
    )
    response = client.post(
        "/api/auth/register", json=ACCOUNT, headers={"Origin": "https://elsewhere.org"}
    )
    assert response.status_code == 403
    monkeypatch.setattr("backend.main.monotonic", lambda: 100)
    for _ in range(20):
        assert client.post("/api/auth/login", json={}).status_code == 422
    assert client.post("/api/auth/register", json=ACCOUNT).status_code == 429
    assert client.post("/api/auth/login/", json=ACCOUNT).status_code == 429
    monkeypatch.setattr("backend.main.monotonic", lambda: 161)
    register(client)


def test_ownership_and_persistence(client):
    register(client)
    saved = client.post("/api/farms", json=FARM)
    assert saved.status_code == 201
    record = saved.json()
    assert record == {"id": record["id"], **FARM}
    url = f"/api/farms/{record['id']}"
    register(client, email="second@example.org")
    assert client.get("/api/farms").json() == []
    assert client.get(url).status_code == 404
    assert client.put(url, json=FARM).status_code == 404
    assert client.delete(url).status_code == 404
    assert client.post("/api/auth/login", json=ACCOUNT).status_code == 200
    assert client.get(url).json() == record
    another = client.post("/api/farms", json={**FARM, "name": "Second"}).json()
    assert client.get("/api/farms?limit=1").json() == [another]
    assert client.get("/api/farms?offset=1").json() == [record]
    assert client.get("/api/farms?limit=101").status_code == 422
    assert client.get("/api/farms").headers["cache-control"] == "no-store"
    changed = {**FARM, "zones": [{**ZONE, "name": "South", "kc": 1.2}, ZONE]}
    assert client.put(url, json=changed).json() == {"id": record["id"], **changed}
    assert client.get(url).json()["zones"] == changed["zones"]
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    with Session(client.app.state.engine) as db:
        assert db.scalar(select(Zone).where(Zone.farm_id == record["id"])) is None


def test_geometry_and_units(client):
    register(client)
    adjacent = [[lng + 0.001, lat] for lng, lat in SQUARE]
    north = {**ZONE, "boundary": SQUARE}
    east = {**ZONE, "name": "East", "boundary": adjacent}
    response = client.post("/api/farms", json={**FARM, "zones": [north, east]})
    assert response.status_code == 201
    record = response.json()
    assert 1.06 < record["zones"][0]["area_ha"] < 1.08
    assert record["zones"][0]["boundary"] == SQUARE
    url = f"/api/farms/{record['id']}"
    for changes in [
        {"owner_id": 2},
        {"latitude": 91},
        {"name": "   "},
        {"zones": []},
        {"zones": [north, {**east, "boundary": SQUARE}]},
        {"zones": [ZONE, {**ZONE, "name": "NORTH"}]},
        {"zones": [{**ZONE, "boundary": [SQUARE[i] for i in (0, 2, 1, 3)]}]},
        {"zones": [{**ZONE, "water_mm": 91}]},
        {"zones": [{**ZONE, "area_ha": 0}]},
        {"zones": [{**ZONE, "kc": 3.1}]},
    ]:
        assert client.put(url, json={**FARM, **changes}).status_code == 422
    assert client.get(url).json() == record
