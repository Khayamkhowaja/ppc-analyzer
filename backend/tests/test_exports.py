import csv
from io import BytesIO, StringIO
from pathlib import Path
from openpyxl import load_workbook
from app.exports import clean


def test_safety():
    for prefix in ("=", " +", "-", "@", "\t=", "\ufeff="):
        assert clean(prefix+"1").startswith("'")
    assert clean(3.5)==3.5


def test_exports(clients):
    admin,seller,password=clients
    path="/api/terms?export=csv"
    assert seller.get(path).status_code==401
    def login(c,name):
        assert c.post("/api/login",json=dict(email=name+"@example.com",password=password)).is_success
    login(admin,"admin")
    assert admin.get(path).status_code==403
    login(seller,"seller")
    data=(Path(__file__).resolve().parents[2]/"sample-data/Demo.csv").read_bytes()
    data=data.replace(b"coffee tumbler",b"=1+1")
    assert seller.post("/api/uploads",files={"file":("demo.csv",data)}).is_success
    def read(view,fmt):
        r=seller.get("/api/"+view+"&export="+fmt)
        assert r.is_success and "attachment" in r.headers["content-disposition"]
        if fmt=="csv":
            return list(csv.reader(StringIO(r.content.decode("utf-8-sig"))))
        book=load_workbook(BytesIO(r.content))
        assert not any(c.data_type=="f" for row in book.active for c in row)
        return list(book.active.values)
    for fmt in ["xlsx","csv"]:
        rows=read("terms?orders=zero&size=1&page=2&sort=spend&direction=asc",fmt)
        assert len(rows)==4 and rows[1][2]=="steel mug" and rows[2][2]=="'=1+1"
        assert float(read("analytics?end=2026-01-07",fmt)[1][6])==86.54
        assert len(read("recommendations?clicks=25&spend=10",fmt))==2
    admin.post("/api/accounts",json=dict(email="other@example.com",password=password))
    login(seller,"other")
    assert seller.get(path).status_code==404

