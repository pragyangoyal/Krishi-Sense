import os
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import (
    JSON,
    BigInteger,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    LargeBinary,
    String,
    UniqueConstraint,
    create_engine,
    event,
)
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship


def database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite:///./krishisense.db")


def make_engine(url: str) -> Engine:
    engine = create_engine(url, pool_pre_ping=True, hide_parameters=True)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def sqlite_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys=ON")

    return engine


def get_db(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine, expire_on_commit=False) as db:
        yield db


DB = Annotated[Session, Depends(get_db)]


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))


class LoginSession(Base):
    __tablename__ = "sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    expires_at: Mapped[int] = mapped_column(BigInteger, index=True)


class Farm(Base):
    __tablename__ = "farms"
    __table_args__ = (Index("ix_farms_owner_id", "owner_id", "id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(80))
    latitude: Mapped[float]
    longitude: Mapped[float]
    zones: Mapped[list["Zone"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="Zone.position"
    )


class Zone(Base):
    __tablename__ = "zones"
    __table_args__ = (UniqueConstraint("farm_id", "position"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    farm_id: Mapped[int] = mapped_column(ForeignKey("farms.id", ondelete="CASCADE"))
    position: Mapped[int]
    name: Mapped[str] = mapped_column(String(80))
    crop: Mapped[str] = mapped_column(String(80))
    stage: Mapped[str] = mapped_column(String(80))
    soil: Mapped[str] = mapped_column(String(80))
    area_ha: Mapped[float]
    capacity_mm: Mapped[float]
    water_mm: Mapped[float]
    kc: Mapped[float]
    boundary: Mapped[list[list[float]] | None] = mapped_column(JSON)


def utc_timestamp() -> str:
    # ISO 8601 preserves the offset when SQLite round-trips timestamps.
    return datetime.now(UTC).isoformat()


class FarmRevision(Base):
    __tablename__ = "farm_revisions"
    __table_args__ = (UniqueConstraint("farm_id", "id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    farm_id: Mapped[int] = mapped_column(ForeignKey("farms.id", ondelete="CASCADE"))
    created_at: Mapped[str] = mapped_column(String(32), default=utc_timestamp)
    kind: Mapped[str] = mapped_column(String(12))
    farm: Mapped[dict] = mapped_column(JSON)


class SavedRun(Base):
    __tablename__ = "saved_runs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["farm_id", "revision_id"],
            ["farm_revisions.farm_id", "farm_revisions.id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("farm_id", "request_id"),
        Index("ix_runs_farm_id", "farm_id", "id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    farm_id: Mapped[int]
    revision_id: Mapped[int]
    request_id: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[str] = mapped_column(String(32), default=utc_timestamp)
    inputs: Mapped[dict] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON)


class SatelliteObservation(Base):
    __tablename__ = "satellite_observations"
    __table_args__ = (
        UniqueConstraint("farm_id", "footprint", "scene_id"),
        Index("ix_satellite_series", "farm_id", "footprint", "acquired_at", "id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    farm_id: Mapped[int] = mapped_column(ForeignKey("farms.id", ondelete="CASCADE"))
    footprint: Mapped[str] = mapped_column(String(64))
    scene_id: Mapped[str] = mapped_column(String(180))
    acquired_at: Mapped[str] = mapped_column(String(32))
    saved_at: Mapped[str] = mapped_column(String(32), default=utc_timestamp)
    observation: Mapped[dict] = mapped_column(JSON)
    map_png: Mapped[bytes] = mapped_column(LargeBinary)
