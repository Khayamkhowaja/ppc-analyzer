import os
from sqlalchemy.engine import make_url
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import DeclarativeBase

ENV = Path(__file__).resolve().parents[2] / ".env"
settings = dotenv_values(ENV, interpolate=False)
if os.getenv("RAILWAY_PROJECT_ID"):
    db = make_url(os.environ["DATABASE_URL"])
    settings.update(
        PGHOST=db.host, PGPORT=str(db.port or 5432), PGUSER=db.username,
        PGPASSWORD=db.password, PGDATABASE=db.database,
        APP_NAME="PPC Analyzer", SESSION_HOURS="8", COOKIE_SECURE="true",
        APP_ORIGIN="https://" + os.getenv("RAILWAY_PUBLIC_DOMAIN", "unconfigured.invalid"),
        MAX_REPORT_ROWS="25000", MAX_UPLOAD_MB="10", DEFAULT_CURRENCY="USD",
        RULE_CLICKS="15", RULE_SPEND="10",
    )


class Base(DeclarativeBase):
    pass


def database_url(config):
    if not config.get("PGPASSWORD"):
        raise ValueError("Missing app database password")
    return URL.create(
        "postgresql+psycopg", username=config["PGUSER"],
        password=config["PGPASSWORD"], host=config["PGHOST"],
        port=int(config["PGPORT"]), database=config["PGDATABASE"],
    )


def make_engine(config):
    return create_engine(database_url(config), pool_pre_ping=True, hide_parameters=True,
                         connect_args={"connect_timeout": 3})

