from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import DeclarativeBase

ENV = Path(__file__).resolve().parents[2] / ".env"
settings = dotenv_values(ENV, interpolate=False)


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

