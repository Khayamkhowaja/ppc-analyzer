from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade():
    op.execute("""
        CREATE TABLE preferences (
            id integer PRIMARY KEY CHECK(id=1), name text NOT NULL, logo text NOT NULL,
            primary_color text NOT NULL, background text NOT NULL,
            clicks integer NOT NULL, spend numeric NOT NULL
        );
        CREATE TABLE activity (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            occurred timestamptz NOT NULL DEFAULT now(),
            actor bigint NOT NULL REFERENCES accounts,
            action text NOT NULL, subject text NOT NULL
        )
    """)


def downgrade():
    op.execute("DROP TABLE activity, preferences")

