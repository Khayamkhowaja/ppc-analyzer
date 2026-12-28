from sqlalchemy import text
from app.main import app
from app.auth import cookie
from app.report_parser import parse
from io import BytesIO
from openpyxl import Workbook
from pathlib import Path


def test_session_expiry(clients):
    _,seller,password=clients
    result=seller.post("/api/login",json=dict(email="seller@example.com",password=password))
    assert "samesite=strict" in result.headers["set-cookie"].lower()
    with app.state.engine.begin() as db:
        assert db.scalar(text("select digest from sessions"))!=seller.cookies.get(cookie)
        assert db.scalar(text("select password_hash from accounts limit 1")).startswith("$argon2id$")
        db.execute(text("update sessions set expires=now()-interval '1 hour'"))
    assert seller.get("/api/terms").status_code==401
    assert seller.get("/api/recommendations?export=xlsx").status_code==401


def test_request_guards(clients):
    a,_,password=clients
    r=a.post("/api/login",json={"password":password})
    assert r.status_code==422 and password not in r.text
    assert r.headers["cache-control"]=="no-store"
    assert a.post("/api/login",content="x"*20000).status_code==413
    assert a.post("/api/login",json={},headers={"X-PPC":"0"}).status_code==403
    assert a.post("/api/login",json={},headers={"origin":"https://other.example"}).status_code==403


def test_excel_zero_and_trailing_blanks():
    import csv
    rows=list(csv.reader((Path(__file__).resolve().parents[2]/"sample-data/Demo.csv").read_text(encoding="utf-8-sig").splitlines()))
    book=Workbook()
    book.active.append(rows[0]+["Optional"])
    rows[1][6]=0
    book.active.append(rows[1])
    output=BytesIO()
    book.save(output)
    assert parse(output.getvalue(),"xlsx")[0]["term"]=="0"

