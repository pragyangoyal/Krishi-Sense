"""Record farm revisions and simulation runs"""

import sqlalchemy as sa
from alembic import op

revision = "d2832474f933"
down_revision = "d10cf6750d04"
branch_labels = None
depends_on = None


def backfill() -> None:
    # Existing rows have no original timestamps. Mark the migration time as an
    # import and keep the exact saved values, including zone order and polygons.
    if op.get_bind().dialect.name == "postgresql":
        op.execute("""
            INSERT INTO farm_revisions (farm_id, created_at, kind, farm)
            SELECT f.id, to_char(now() AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
                   'imported', json_build_object(
                       'id', f.id, 'name', f.name, 'latitude', f.latitude, 'longitude', f.longitude,
                       'zones', (SELECT json_agg(to_jsonb(z) - 'id' - 'farm_id' - 'position'
                                                 ORDER BY z.position)
                                 FROM zones z WHERE z.farm_id = f.id))
            FROM farms f
        """)
    else:
        op.execute("""
            INSERT INTO farm_revisions (farm_id, created_at, kind, farm)
            SELECT f.id, strftime('%Y-%m-%dT%H:%M:%fZ','now'), 'imported', json_object(
                'id', f.id, 'name', f.name, 'latitude', f.latitude, 'longitude', f.longitude,
                'zones', json((SELECT json_group_array(json_object(
                    'name', z.name, 'crop', z.crop, 'stage', z.stage, 'soil', z.soil,
                    'area_ha', z.area_ha, 'capacity_mm', z.capacity_mm,
                    'water_mm', z.water_mm, 'kc', z.kc, 'boundary', json(z.boundary)))
                    FROM (SELECT * FROM zones WHERE farm_id = f.id ORDER BY position) z)))
            FROM farms f
        """)


def upgrade() -> None:
    op.create_table(
        "farm_revisions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("farm_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(length=32), nullable=False),
        sa.Column("kind", sa.String(length=12), nullable=False),
        sa.Column("farm", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("farm_id", "id"),
    )
    op.create_table(
        "saved_runs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("farm_id", sa.Integer(), nullable=False),
        sa.Column("revision_id", sa.Integer(), nullable=False),
        sa.Column("request_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.String(length=32), nullable=False),
        sa.Column("inputs", sa.JSON(), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["farm_id", "revision_id"],
            ["farm_revisions.farm_id", "farm_revisions.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("farm_id", "request_id"),
    )
    op.create_index("ix_runs_farm_id", "saved_runs", ["farm_id", "id"], unique=False)
    backfill()


def downgrade() -> None:
    op.drop_index("ix_runs_farm_id", table_name="saved_runs")
    op.drop_table("saved_runs")
    op.drop_table("farm_revisions")
