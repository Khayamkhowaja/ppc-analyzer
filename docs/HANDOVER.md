# Operator handover

## Optional Docker Compose installation

Use Docker Engine with Linux containers and Compose v2. Stop the Windows preview or use a different machine. Use a fresh project folder and volume. Docker was not available on the development machine. Validate these steps before handing over a container deployment.

1. Copy .env.example to .env. Set PGHOST=db, PGPORT=5432, PGUSER=ppc_app, PGDATABASE=ppc_analyzer. Set PGPASSWORD to a new random alphanumeric secret of 32 or more characters. Set POSTGRES_ADMIN_PASSWORD to a different fresh random secret for this container only. Keep both private. Keep scripts/init-db.sh in LF format.
2. Run docker compose config --quiet then docker compose up -d --build. Check docker compose ps and docker compose logs app. The database initializes only on a new volume. The app migrates automatically. Editing credentials in .env later does not rotate PostgreSQL passwords.
3. Run docker compose exec app python create_admin.py once. Open http://127.0.0.1:5173/api/ready and check for ready. Open the root address to sign in. Run docker compose stop to pause, docker compose start to resume. Preserve the pgdata volume. Never remove it during an upgrade.
4. The database is internal. Only the app binds to loopback. For shared deployment use a TLS reverse proxy, forward the original Origin and Host, set APP_ORIGIN to the exact HTTPS origin without a trailing slash and COOKIE_SECURE=true. Limit request sizes at the proxy and configure trusted proxy addresses and rate limits. Keep secret files readable only to the operator and runtime. Verify client IP handling before onboarding users. Disable request URL logging where filters are sensitive. Test on staging and arrange a security review before public use.

## Acceptance checklist

- Client creates the first administrator privately. Admin Settings controls name, PNG logo, primary and background colors, and default minimum clicks and spend. Saved settings override .env defaults. Refresh open tabs after changes. Create a separate test seller with a unique email and password. Admin password resets are manual. Keep a second trusted recovery administrator.
- Sign in as the test seller. Reports imports Demo.csv once. Demo.xlsx should show Duplicate. Expect five rows, USD 86.54 spend, 239.94 sales, 126 clicks, six orders and 36.07% ACOS. At 15 clicks and 10 spend, expect two suggestions totaling 41.90. No campaign changes are made. Flagged historical cost is an upper-bound scenario.
- Search terms supports filtering, sorting and pagination. Export CSV and XLSX on each seller tab. Dashboard exports totals, period breakdown and top terms. Do not sum these sections together. Search terms and recommendations export all applied matches. Undefined ratios are blank. Percentages are percentage points.
- Check admin Uploads, Errors and Activity. Verify a second seller sees no reports. Suspend the test accounts when done. Do not use the demo seller for client imports.

## Report and data rules

Use UTF-8 comma-separated CSV or one values-only XLSX sheet. Use ISO or US dates. Include Date or Start Date and End Date, Campaign Name, Ad Group Name, Customer Search Term, Impressions, Clicks, Spend, matching sales and order columns. Include Currency, Match Type and Targeting consistently. Missing currency defaults to USD. Attribution preference is 7, 14, 30, 1 day then generic totals. Use one advertising account per seller. Only complete periods inside date filters count. Same-term overlaps within campaign, ad group, targeting, match type and currency reject the whole import. No automatic replacements. Default limits are 10 MiB and 25,000 rows. Retain original reports separately.

## Schema and editing

Accounts own sessions, uploads and search_terms. Uploads own metrics through a composite owner/upload key. Login_attempts limits attempts. Activity references the acting account. Preferences holds one workspace configuration. Alembic_version tracks migrations. New schema changes belong in backend/migrations/versions. Never edit a deployed migration. Rebuild the frontend after editing and restart the API after backend or .env changes.

Run npm.cmd test and npm.cmd run build inside frontend. From backend run ../.venv/Scripts/python.exe -m pytest -q and optionally ../.venv/Scripts/python.exe benchmark.py against a migrated staging database. Browser checks use check_ui.py, Microsoft Edge, port 8515 and Playwright resolvable from scripts/check_reports.cjs. Install Playwright locally in the project root with npm install --no-save playwright for QA only. Tests use temporary tables. Run scripts/licenses.py from the root after changing dependencies. Preserve dependency notices when distributing builds.

Before sign-off transfer the ZIP and checksum, agree backup ownership and retention, verify a separate restore and record acceptance. Keep passwords, live data and backups out of source deliveries.

