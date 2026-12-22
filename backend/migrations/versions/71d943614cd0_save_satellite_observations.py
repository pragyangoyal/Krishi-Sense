"""Save satellite observations by farm and zone footprint."""

import sqlalchemy as sa
from alembic import op

revision = "71d943614cd0"
down_revision = "d2832474f933"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "satellite_observations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "farm_id",
            sa.Integer(),
            sa.ForeignKey("farms.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("footprint", sa.String(64), nullable=False),
        sa.Column("scene_id", sa.String(180), nullable=False),
        sa.Column("acquired_at", sa.String(32), nullable=False),
        sa.Column("saved_at", sa.String(32), nullable=False),
        sa.Column("observation", sa.JSON(), nullable=False),
        sa.Column("map_png", sa.LargeBinary(), nullable=False),
        sa.UniqueConstraint("farm_id", "footprint", "scene_id"),
    )
    op.create_index(
        "ix_satellite_series",
        "satellite_observations",
        ["farm_id", "footprint", "acquired_at", "id"],
    )


def downgrade():
    op.drop_table("satellite_observations")
