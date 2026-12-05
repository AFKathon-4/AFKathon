"""Create the knowledge graph snapshot table."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "knowledge_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "knowledge_graphs",
        sa.Column("graph_id", sa.String(), primary_key=True),
        sa.Column("version", sa.Integer(), primary_key=True),
        sa.Column("payload", JSONB(), nullable=False),
    )


def downgrade():
    op.drop_table("knowledge_graphs")
