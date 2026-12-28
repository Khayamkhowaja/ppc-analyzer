#!/bin/bash
(
set -eu
psql -v ON_ERROR_STOP=1 --username postgres --dbname postgres <<'SQL'
\getenv secret APP_PASSWORD
CREATE ROLE ppc_app LOGIN PASSWORD :'secret';
CREATE DATABASE ppc_analyzer OWNER ppc_app;
SQL
)
