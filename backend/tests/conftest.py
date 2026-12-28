import secrets
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.main import app, engine
from app.auth import NewAccount, create_account, cookie
from app.database import settings

headers = {"X-PPC": "1", "Origin": settings["APP_ORIGIN"]}


@pytest.fixture
def clients():
    # PostgreSQL temporary tables shadow production tables on this connection.
    from sqlalchemy import create_engine
    from sqlalchemy.pool import StaticPool
    isolated = create_engine(engine.url, poolclass=StaticPool)
    with isolated.begin() as db:
        for table in ["accounts", "sessions", "login_attempts", "uploads", "search_terms","preferences","activity"]:
            db.execute(text(f"CREATE TEMP TABLE {table} (LIKE public.{table} INCLUDING ALL)"))
        db.execute(text("SET search_path TO pg_temp"))
        password = secrets.token_urlsafe()
        for role in ["admin","seller"]:
            create_account(db, NewAccount(email=role+"@example.com", password=password, role=role))
    app.state.engine = isolated
    try:
        yield TestClient(app, headers=headers), TestClient(app, headers=headers), password
    finally:
        app.state.engine = engine
        isolated.dispose()



