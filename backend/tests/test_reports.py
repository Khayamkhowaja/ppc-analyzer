from pathlib import Path

import pytest
from app.report_parser import parse, InvalidReport, fingerprint

samples = Path(__file__).resolve().parents[2]/"sample-data"
csv = (samples/"Demo.csv").read_bytes()
excel = (samples/"Demo.xlsx").read_bytes()


def test_equivalent():
    rows = parse(csv,"csv")
    assert fingerprint(rows)==fingerprint(parse(excel,"xlsx"))
    assert len(rows)==5 and str(rows[0]["spend"])=="35.420000"
    assert rows[0]["attribution"]==7


@pytest.mark.parametrize("old,new",[(b"Clicks",b"Views"),(b"35.42",b"-3"),
    (b"2026-01-07",b"2025-01-01"),(b"1240",b"0.5"),(b"blue insulated mug",b"")])
def test_bad_input(old,new):
    with pytest.raises(InvalidReport):
        parse(csv.replace(old,new),"csv")


def test_import(clients):
    admin, seller, password = clients
    def send(client,data=csv,name="demo.csv"):
        return client.post("/api/uploads",files={"file":(name,data)})
    def login(client,name):
        assert client.post("/api/login",json={"email":name+"@example.com","password":password}).status_code==200
    assert send(seller).status_code==401
    login(admin,"admin")
    assert send(admin).status_code==403
    login(seller,"seller")
    assert send(seller).json()["rows"]==5
    assert send(seller,excel,"renamed.xlsx").status_code==409
    assert send(seller,csv.replace(b"35.42",b"40")).status_code==422
    assert send(seller,b"broken","invalid.xlsx").status_code==422
    assert send(seller,csv.replace(b"2026-01",b"2026-02")).status_code==200
    assert [r["status"] for r in seller.get("/api/uploads").json()["items"]]==[
        "Imported","Rejected","Rejected","Duplicate","Imported"]
    assert admin.post("/api/accounts",json=dict(email="other@example.com",password=password)).status_code==201
    login(seller,"other")
    assert seller.get("/api/uploads").json()["items"]==[]
    assert send(seller,excel,"data.xlsx").json()["rows"]==5

