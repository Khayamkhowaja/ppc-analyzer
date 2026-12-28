from bisect import bisect_right
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, UploadFile, Query
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .preferences import log_event
from .auth import current, database
from .database import settings
from .report_parser import InvalidReport, parse, fingerprint

router = APIRouter(prefix="/api/uploads")
LIMIT = int(settings["MAX_UPLOAD_MB"])*1024**2


def seller(user=Depends(current)):
    if user["role"]!="seller":
        raise HTTPException(403, "Use a seller account to import reports.")
    return user["id"]


@router.get("")
def history(offset: int=Query(0,ge=0), owner=Depends(seller), db=Depends(database)):
    result = db.execute(text("""
        SELECT id,filename,created_at,status,detail,rows_count FROM uploads
        WHERE owner_id=:owner ORDER BY id DESC LIMIT 11 OFFSET :offset
    """),dict(owner=owner,offset=offset)).mappings().all()
    return {"items":[dict(r) for r in result[:10]], "more":len(result)>10}


def validate_periods(rows, owner, db):
    last = {}
    periods = {}
    for row in sorted(rows,key=lambda r:r["start_date"]):
        key = row["identity_key"]
        if key in last and last[key]>=row["start_date"]:
            raise InvalidReport("Repeated or overlapping search term rows in this file. Check the date ranges.")
        last[key] = row["end_date"]
        periods.setdefault(key, []).append((row["start_date"], row["end_date"]))
    existing = db.execute(text("""
        SELECT identity_key,start_date,end_date FROM search_terms
        WHERE owner_id=:owner AND identity_key=ANY(:keys)
        AND start_date<=:finish AND end_date>=:start
    """),dict(owner=owner,keys=list(last),start=min(r["start_date"] for r in rows),
              finish=max(last.values())))
    for key,start,end in existing:
        i = bisect_right(periods[key], (end,date.max))
        if i and periods[key][i-1][1]>=start:
            raise InvalidReport("Overlaps previously imported terms. Export only uncovered dates.")


@router.post("")
def upload(file:UploadFile, owner=Depends(seller), db=Depends(database)):
    name = (file.filename or "report").replace(chr(0),"").split("/")[-1][:255]
    def record(status,detail,count=0,signature=None):
        log_event(db,owner,'Upload · '+status,name)
        return db.scalar(text("""
            INSERT INTO uploads(owner_id,filename,status,detail,rows_count,fingerprint)
            VALUES(:owner,:name,:status,:detail,:count,:signature) RETURNING id
        """),dict(owner=owner,name=name,status=status,detail=detail,count=count,signature=signature))
    try:
        data = file.file.read(LIMIT+1)
        if len(data)>LIMIT:
            raise InvalidReport("File exceeds the upload size limit.")
        try:
            rows = parse(data,name.rsplit(".",1)[-1].lower())
        except InvalidReport:
            raise
        except Exception as exc:
            raise InvalidReport("Cannot read report. Use UTF-8 CSV or a valid XLSX workbook.") from exc
        signature = fingerprint(sorted(fingerprint(r) for r in rows))
        db.execute(text("SELECT id FROM accounts WHERE id=:owner FOR UPDATE"),dict(owner=owner))
        if db.scalar(text("SELECT id FROM uploads WHERE owner_id=:owner AND fingerprint=:sig"),
                     dict(owner=owner,sig=signature)):
            detail = "This report has already been imported."
            record("Duplicate",detail)
            return JSONResponse({"detail":detail},409)
        validate_periods(rows,owner,db)
    except InvalidReport as exc:
        record("Rejected",str(exc))
        return JSONResponse({"detail":str(exc)},422)
    detail = f"{min(r['start_date'] for r in rows)} to {max(r['end_date'] for r in rows)}"
    uid = record("Imported",detail,len(rows),signature)
    for row in rows:
        row.update(owner_id=owner,upload_id=uid)
    fields = list(rows[0])  # keys from the parser only
    stmt = text("INSERT INTO search_terms ("+",".join(fields)+") VALUES (:"+",:".join(fields)+")")
    db.execute(stmt,rows)
    return {"id":uid,"rows":len(rows)}


