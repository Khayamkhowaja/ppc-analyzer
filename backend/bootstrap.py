"""Run locally once. Never change an existing role or database owner."""
import secrets

import psycopg
from dotenv import set_key
from psycopg import sql
from sqlalchemy import text

from app.database import ENV, settings, make_engine


def bootstrap(cfg):
    role, db = cfg["PGUSER"], cfg["PGDATABASE"]
    if (role, db) != ("ppc_app", "ppc_analyzer") or cfg["PGHOST"] not in ("localhost", "127.0.0.1"):
        raise ValueError("Check local database settings")
    if not cfg.get("POSTGRES_ADMIN_PASSWORD"):
        raise SystemExit("Set POSTGRES_ADMIN_PASSWORD locally in .env first.")
    with psycopg.connect(host=cfg["PGHOST"], port=int(cfg["PGPORT"]),
                         user="postgres", password=cfg["POSTGRES_ADMIN_PASSWORD"],
                         dbname="postgres", autocommit=True, connect_timeout=5) as conn:
        owner = conn.execute("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=%s",
                             (db,)).fetchone()
        if owner and owner[0] != role:
            raise SystemExit("Existing database has another owner. Stopped.")
        exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)).fetchone()
        if exists and not cfg.get("PGPASSWORD"):
            raise SystemExit("Role exists. Provide its existing password in PGPASSWORD.")
        if not exists:
            cfg["PGPASSWORD"] = cfg.get("PGPASSWORD") or secrets.token_urlsafe(36)
            set_key(str(ENV), "PGPASSWORD", cfg["PGPASSWORD"])
            verifier = conn.pgconn.encrypt_password(cfg["PGPASSWORD"].encode(),
                                                    role.encode(), b"scram-sha-256")
            conn.execute(sql.SQL("CREATE ROLE ppc_app LOGIN PASSWORD {}").format(
                sql.Literal(verifier.decode())))
        if not owner:
            conn.execute("CREATE DATABASE ppc_analyzer OWNER ppc_app")
    with make_engine(cfg).connect() as connection:
        connection.execute(text("SELECT 1"))
    set_key(str(ENV), "POSTGRES_ADMIN_PASSWORD", "", quote_mode="never")
    print("Database connected. Temporary admin password cleared.")


if __name__ == "__main__":
    bootstrap(settings)

