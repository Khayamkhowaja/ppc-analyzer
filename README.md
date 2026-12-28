# PPC Analyzer 1.0 • self-hosted source handover

Start with a fresh copy on the receiving machine. Use Windows setup OR Docker. Internet access is needed to install dependencies. Import English Sponsored Products search term reports manually. No Amazon account connection, SMTP service, n8n, cloud database or external analytics is required.

## Windows setup

Install Python 3.12 with the py launcher, Node 24, and PostgreSQL 19 with command-line tools. Start PostgreSQL on localhost port 5432. Use a fresh database instance or confirm that ppc_app and ppc_analyzer are unused. From the extracted root in PowerShell run:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock
    Copy-Item .env.example .env
    notepad .env

Only copy the template on first install. Enter the local postgres password in POSTGRES_ADMIN_PASSWORD privately. Leave PGPASSWORD blank. Save and close the editor. Run each line separately and stop on errors.

    .\.venv\Scripts\python.exe backend/bootstrap.py
    .\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
    Set-Location frontend
    npm.cmd ci
    npm.cmd run build
    Set-Location ..
    .\Create-Admin.cmd
    .\Start-PPC.cmd

Bootstrap generates an application password and clears the admin field on success. Clear that field manually after a failure. Keep .env private. Never run bootstrap on a client database already in use. Choose a unique first-admin password privately. Open http://127.0.0.1:5173 and use this exact origin. Keep the two minimized processes running. Close them to stop. For subsequent starts use Start-PPC.cmd alone. On this development laptop the existing .venv uses an embedded Python runtime. Always recreate it on another machine.

## Handover map

- docs/HANDOVER.md covers Docker, deployment, acceptance and editing.
- docs/BACKUP.md covers backup, restore and recovery.
- docs/schema.sql is a snapshot generated from Alembic revision 0004. Use Alembic to install.
- DEPENDENCIES.md lists the Python and npm lockfile inventories and runtime licenses.
- backend/app contains API modules. frontend/src contains React views. sample-data and frontend/public contain the same fictional sample in two formats.
- No workflows are installed or exported. There is no dependency on n8n.

Keep the local preview private. Public hosting requires deployment configuration and independent review. Third-party components retain their own licenses. Agree source ownership, support and redistribution terms separately with the client.

