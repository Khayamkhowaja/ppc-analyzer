import os
from alembic import context
from sqlalchemy import text
from app.database import Base, make_engine, settings

if context.is_offline_mode():
    context.configure(url="postgresql+psycopg://", literal_binds=True,
                      target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
else:
    with make_engine(settings).begin() as connection:
        if connection.scalar(text("SELECT current_database()")) != ("railway" if os.getenv("RAILWAY_PROJECT_ID") else "ppc_analyzer"):
            raise RuntimeError("Unexpected database")
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()

