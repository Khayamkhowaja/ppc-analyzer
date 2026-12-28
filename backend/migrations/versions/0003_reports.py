"""Seller imports and search term metrics."""
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.execute("""
    CREATE TABLE uploads (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        owner_id bigint NOT NULL REFERENCES accounts,
        filename text NOT NULL, created_at timestamptz DEFAULT now() NOT NULL,
        status text NOT NULL CHECK(status IN ('Imported','Duplicate','Rejected')),
        detail text NOT NULL, rows_count integer NOT NULL DEFAULT 0,
        fingerprint text, UNIQUE(owner_id, fingerprint), UNIQUE(owner_id,id)
    );
    CREATE TABLE search_terms (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        owner_id bigint NOT NULL, upload_id bigint NOT NULL,
        FOREIGN KEY(owner_id,upload_id) REFERENCES uploads(owner_id,id) ON DELETE CASCADE,
        start_date date NOT NULL, end_date date NOT NULL,
        campaign text NOT NULL, ad_group text NOT NULL, term text NOT NULL,
        targeting text NOT NULL, match_type text NOT NULL,
        currency text NOT NULL, attribution integer NOT NULL,
        impressions bigint NOT NULL, clicks bigint NOT NULL, orders bigint NOT NULL,
        spend numeric(18,6) NOT NULL, sales numeric(18,6) NOT NULL,
        identity_key text NOT NULL
    );
    CREATE INDEX term_lookup ON search_terms(owner_id,identity_key,start_date,end_date)
    """)


def downgrade():
    op.execute("DROP TABLE search_terms, uploads")

