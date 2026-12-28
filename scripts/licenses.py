import json
from importlib.metadata import distribution
from pathlib import Path

lines=["# Dependency inventory","","Package | Version | License","---|---|---"]
for spec in Path("backend/requirements.lock").read_text(encoding="utf-8-sig").splitlines():
    if not spec.strip():
        continue
    name,version=spec.split("==")
    meta=distribution(name).metadata
    license=meta.get("License-Expression") or meta.get("License") or next(
        (c.split(" :: ")[-1] for c in meta.get_all("Classifier",[]) if c.startswith("License :: OSI Approved ::")), "CHECK")
    lines.append(f"Python {name} | {version} | {license.strip().splitlines()[0][:130]}")
for key,pkg in json.loads(Path("frontend/package-lock.json").read_text())["packages"].items():
    if key:
        lines.append(f"npm {key.split('node_modules/')[-1]} | {pkg['version']} | {pkg.get('license','CHECK')}")
lines.extend(["","Runtime / optional tools | License","---|---","Python 3.12 | PSF-2.0",
"Node.js 24 | MIT and bundled notices","PostgreSQL 19 | PostgreSQL",
"Playwright (optional browser QA) | Apache-2.0","Microsoft Edge (optional browser QA) | Microsoft terms",
"Docker Engine (optional) | Apache-2.0","Docker Compose (optional) | Apache-2.0",
"Docker Desktop (optional) | Docker Subscription Service Agreement",
"Debian base layers | Individual component licenses in /usr/share/doc"])
Path("DEPENDENCIES.md").write_text("\n".join(lines),encoding="utf8")

