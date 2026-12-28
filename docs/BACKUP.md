# Backup and recovery

Back up before updates and daily while active. Keep encrypted copies on a separate device, restrict access and test restores. Archives contain emails, password hashes, report data, settings and activity. Keep the matching source version and encrypted configuration separately.

## Windows

Run from the project root with the configured application account and matching PostgreSQL utilities.

    .\.venv\Scripts\python.exe scripts/backup.py "I:\PPC-Backups"

Choose a private destination that exists on the operator machine. Require a successful exit and archive listing. An archive listing alone does not prove recovery.

Restore to a separate fresh PostgreSQL instance. Create the ppc_app role and empty ppc_analyzer database using bootstrap on that instance. Do not run migrations or create an administrator before restore. Set the destination connection parameters in its .env. Run the following in the PostgreSQL bin directory using the new instance host and port and enter the destination password privately.

    .\pg_restore.exe -h localhost -p 5432 -U ppc_app -W -d ppc_analyzer --no-owner --no-privileges --single-transaction "I:\PPC-Backups\REPLACE.dump"

## Compose

Use a private directory for the output. Choose a unique archive name. Avoid binary redirection in Windows PowerShell.

    docker compose exec db pg_dump -U postgres -d ppc_analyzer -Fc --exclude-table-data=sessions --exclude-table-data=login_attempts -f /tmp/ppc.dump
    docker compose cp db:/tmp/ppc.dump ./ppc.dump
    docker compose exec db pg_restore --list /tmp/ppc.dump

For recovery use a different, fresh Compose project and volume. Run docker compose up -d db only, wait for healthy status, then run:

    docker compose cp ./ppc.dump db:/tmp/restore.dump
    docker compose exec db pg_restore -U postgres --role=ppc_app -d ppc_analyzer --no-owner --no-privileges --single-transaction /tmp/restore.dump
    docker compose up -d app

Remove temporary archive copies securely after verification. Do not overwrite a live database. Both methods exclude active sessions and throttle records. After restore apply outstanding migrations, check /api/ready, sign in with a restored account, compare upload counts, totals and branding, and verify seller isolation. Keep the previous installation available until acceptance. If verification fails, keep using the original instance and investigate the isolated restore.

