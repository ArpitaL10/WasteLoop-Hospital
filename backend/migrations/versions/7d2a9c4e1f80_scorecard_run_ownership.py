"""Add hospital ownership and calculation details to scorecard runs.

Revision ID: 7d2a9c4e1f80
Revises: 0c196c7f6f32
Create Date: 2026-11-06
"""

from alembic import op
import sqlalchemy as sa


revision = "7d2a9c4e1f80"
down_revision = "0c196c7f6f32"
branch_labels = None
depends_on = None


def upgrade():
    # Legacy illustrative runs remain NULL-scoped and are intentionally not
    # visible through tenant-scoped scorecard endpoints.
    op.add_column(
        "scorecard_runs",
        sa.Column("hospital_id", sa.Integer(), nullable=True),
    )
    op.add_column(
        "scorecard_runs",
        sa.Column("assessed_by_user_id", sa.Integer(), nullable=True),
    )
    op.add_column(
        "scorecard_runs",
        sa.Column("assessment_label", sa.String(length=150), nullable=True),
    )
    op.add_column(
        "scorecard_runs",
        sa.Column("calculation_snapshot", sa.JSON(), nullable=True),
    )
    op.create_foreign_key(
        "fk_scorecard_runs_hospital_id_hospitals",
        "scorecard_runs",
        "hospitals",
        ["hospital_id"],
        ["id"],
    )
    op.create_foreign_key(
        "fk_scorecard_runs_assessed_by_user_id_users",
        "scorecard_runs",
        "users",
        ["assessed_by_user_id"],
        ["id"],
    )
    op.create_index(
        "ix_scorecard_runs_hospital_id",
        "scorecard_runs",
        ["hospital_id"],
    )

    op.add_column(
        "scorecard_test_results",
        sa.Column("adjusted_score", sa.Float(), nullable=True),
    )


def downgrade():
    op.drop_column("scorecard_test_results", "adjusted_score")
    op.drop_index("ix_scorecard_runs_hospital_id", table_name="scorecard_runs")
    op.drop_constraint(
        "fk_scorecard_runs_assessed_by_user_id_users",
        "scorecard_runs",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_scorecard_runs_hospital_id_hospitals",
        "scorecard_runs",
        type_="foreignkey",
    )
    op.drop_column("scorecard_runs", "calculation_snapshot")
    op.drop_column("scorecard_runs", "assessment_label")
    op.drop_column("scorecard_runs", "assessed_by_user_id")
    op.drop_column("scorecard_runs", "hospital_id")
