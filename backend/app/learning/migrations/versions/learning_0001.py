"""Create learning attempts, completions, and privacy-safe shared graph tables."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "learning_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "learning_attempts",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=128), nullable=False),
        sa.Column("attempt_id", sa.String(length=128), nullable=False),
        sa.Column("concept_id", sa.String(length=128), nullable=False),
        sa.Column("question_id", sa.String(length=128), nullable=False),
        sa.Column("answer", sa.String(length=512), nullable=False),
        sa.Column("correct", sa.Boolean(), nullable=False),
        sa.Column("explanation", sa.String(length=1024), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("session_id", "attempt_id", name="uq_learning_attempt_session_attempt"),
    )
    op.create_index("ix_learning_attempts_session_id", "learning_attempts", ["session_id"])
    op.create_index("ix_learning_attempts_concept_id", "learning_attempts", ["concept_id"])

    op.create_table(
        "learning_completions",
        sa.Column("record_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=128), nullable=False),
        sa.Column("attempt_id", sa.String(length=128), nullable=False),
        sa.Column("concept_id", sa.String(length=128), nullable=False),
        sa.Column("elapsed_seconds", sa.Integer(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("session_id", "attempt_id", name="uq_learning_completion_session_attempt"),
    )
    op.create_index("ix_learning_completions_session_id", "learning_completions", ["session_id"])
    op.create_index("ix_learning_completions_concept_id", "learning_completions", ["concept_id"])

    op.create_table(
        "learning_shared_graphs",
        sa.Column("share_id", sa.String(length=64), primary_key=True),
        sa.Column("graph_id", sa.String(length=128), nullable=False),
        sa.Column("graph_version", sa.Integer(), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("public_graph", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_learning_shared_graphs_graph_id", "learning_shared_graphs", ["graph_id"])


def downgrade():
    op.drop_index("ix_learning_shared_graphs_graph_id", table_name="learning_shared_graphs")
    op.drop_table("learning_shared_graphs")
    op.drop_index("ix_learning_completions_concept_id", table_name="learning_completions")
    op.drop_index("ix_learning_completions_session_id", table_name="learning_completions")
    op.drop_table("learning_completions")
    op.drop_index("ix_learning_attempts_concept_id", table_name="learning_attempts")
    op.drop_index("ix_learning_attempts_session_id", table_name="learning_attempts")
    op.drop_table("learning_attempts")
