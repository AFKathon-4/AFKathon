import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "diagnosis_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "diagnosis_sessions",
        sa.Column("session_id", sa.String(), primary_key=True),
        sa.Column("graph_id", sa.String(), nullable=False),
        sa.Column("graph_version", sa.Integer(), nullable=False),
        sa.Column("state_version", sa.Integer(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
    )


def downgrade():
    op.drop_table("diagnosis_sessions")
