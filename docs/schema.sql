BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

INSERT INTO alembic_version (version_num) VALUES ('0001') RETURNING alembic_version.version_num;

-- Running upgrade 0001 -> 0002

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
        CREATE INDEX login_time ON login_attempts(attempted);

UPDATE alembic_version SET version_num='0002' WHERE alembic_version.version_num = '0001';

-- Running upgrade 0002 -> 0003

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
    CREATE INDEX term_lookup ON search_terms(owner_id,identity_key,start_date,end_date);

UPDATE alembic_version SET version_num='0003' WHERE alembic_version.version_num = '0002';

-- Running upgrade 0003 -> 0004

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
        );

UPDATE alembic_version SET version_num='0004' WHERE alembic_version.version_num = '0003';

COMMIT;

