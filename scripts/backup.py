"""Local Windows custom-format backup. Never overwrite a previous archive."""
from datetime import datetime
from pathlib import Path
import os
import shutil
import subprocess
import sys
from dotenv import dotenv_values

cfg=dotenv_values(Path(__file__).resolve().parents[1]/".env",interpolate=False)
if len(sys.argv)!=2 or not cfg.get("PGPASSWORD"):
    sys.exit("Supply a backup directory and configure .env first.")
folder=Path(sys.argv[1]).resolve()
folder.mkdir(parents=True,exist_ok=True)
archive=folder/datetime.now().strftime("ppc-%Y%m%d-%H%M%S-%f.dump")
env={**os.environ,**{k:cfg[k] for k in ("PGHOST","PGPORT","PGUSER","PGDATABASE","PGPASSWORD")}}
def tool(name):
    return shutil.which(name) or str(Path("C:/Program Files/PostgreSQL/19/bin")/(name+".exe"))
with archive.open("xb") as file:
    subprocess.run([tool("pg_dump"),"-w","-Fc","--exclude-table-data=sessions",
                    "--exclude-table-data=login_attempts"],env=env,stdout=file,check=True)
subprocess.run([tool("pg_restore"),"--list",str(archive)],stdout=subprocess.DEVNULL,check=True)
print("Archive readable:",archive)

