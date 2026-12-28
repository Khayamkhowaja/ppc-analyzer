"""Local accounts and revocable sessions."""
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.execute("""
        CREATE TABLE accounts (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            email text UNIQUE NOT NULL,
            password_hash text NOT NULL,
            role text NOT NULL CHECK (role IN ('admin','seller')),
            active boolean NOT NULL DEFAULT true
        );
        CREATE TABLE sessions (
            digest text PRIMARY KEY,
            account_id bigint NOT NULL REFERENCES accounts ON DELETE CASCADE,
            expires timestamptz NOT NULL
        );
        CREATE INDEX session_owner ON sessions(account_id);
        CREATE TABLE login_attempts (
            source text NOT NULL, email text NOT NULL,
            attempted timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX login_time ON login_attempts(attempted)
    """)


def downgrade():
    op.execute("DROP TABLE login_attempts, sessions, accounts")

