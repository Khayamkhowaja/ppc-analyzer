from base64 import b64decode
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from .auth import admin, database
from .preferences import preferences, log_event

router = APIRouter(prefix="/api")
color = r"^#[a-fA-F0-9]{6}$"


class Preferences(BaseModel):
    name: str = Field(min_length=1,max_length=48)
    primary_color: str = Field(pattern=color)
    background: str = Field(pattern=color)
    clicks: int = Field(ge=1,le=1000000)
    spend: float = Field(ge=0,le=100000000,allow_inf_nan=False)
    logo: str = Field(max_length=350000)


@router.get("/branding")
def branding(db=Depends(database)):
    values = preferences(db)
    return {k:values[k] for k in ("name","logo","primary_color","background")}


@router.get("/admin/settings")
def read_settings(user=Depends(admin),db=Depends(database)):
    return preferences(db)


@router.put("/admin/settings")
def save(data: Preferences,user=Depends(admin),db=Depends(database)):
    data.name = data.name.strip()
    if not data.name or chr(0) in data.name:
        raise HTTPException(400,"Enter a workspace name.")
    if data.logo:
        prefix = "data:image/png;base64,"
        try:
            image = b64decode(data.logo.removeprefix(prefix),validate=True)
        except ValueError:
            image = b""
        if (not data.logo.startswith(prefix) or not image.startswith(b"\x89PNG\r\n\x1a\n")
            or image[12:16]!=b"IHDR" or len(image)>256*1024
            or any(not 1<=int.from_bytes(image[i:i+4],"big")<=1024 for i in (16,20))):
            raise HTTPException(400,"Use a PNG up to 256 KB and 1024 × 1024 pixels.")
    db.execute(text("""
        INSERT INTO preferences VALUES(1,:name,:logo,:primary_color,:background,:clicks,:spend)
        ON CONFLICT(id) DO UPDATE SET name=:name,logo=:logo,primary_color=:primary_color,
            background=:background,clicks=:clicks,spend=:spend
    """),data.model_dump())
    log_event(db,user["id"],"Updated workspace settings",f"{data.clicks} clicks · {data.spend:g} spend")
    return data


@router.get("/admin/history")
def history(view: Literal["Uploads","Errors","Activity"]="Uploads",
            offset:int=Query(0,ge=0),user=Depends(admin),db=Depends(database)):
    if view=="Activity":
        sql = """SELECT a.id,a.occurred AS created_at,u.email,a.action AS title,a.subject AS detail
                 FROM activity a JOIN accounts u ON u.id=a.actor"""
    else:
        sql = """SELECT a.id,a.created_at,u.email,a.filename AS title,a.status,a.detail,a.rows_count
                 FROM uploads a JOIN accounts u ON u.id=a.owner_id"""
        if view=="Errors":
            sql+=" WHERE a.status IN ('Rejected','Duplicate')"
    rows=db.execute(text(sql+" ORDER BY a.id DESC LIMIT 16 OFFSET :offset"),
                    dict(offset=offset)).mappings().all()
    stats=db.execute(text("""SELECT count(*) FILTER(WHERE status='Imported') AS imported,
        count(*) FILTER(WHERE status!='Imported') AS issues FROM uploads""")).mappings().one()
    return dict(**stats,items=[dict(r) for r in rows[:15]],more=len(rows)>15)

