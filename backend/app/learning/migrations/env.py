from alembic import context

from app.learning.models import LearningBase
from app.shared.db import engine

if context.is_offline_mode():
    context.configure(
        dialect_name="postgresql",
        target_metadata=LearningBase.metadata,
        version_table="alembic_version_learning",
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    with engine().connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=LearningBase.metadata,
            version_table="alembic_version_learning",
        )
        with context.begin_transaction():
            context.run_migrations()
