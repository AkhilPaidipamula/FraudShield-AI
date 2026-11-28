from alembic import context
from backend.app.db import engine, md

with engine.connect() as conn:
    context.configure(connection=conn, target_metadata=md)
    with context.begin_transaction():
        context.run_migrations()
