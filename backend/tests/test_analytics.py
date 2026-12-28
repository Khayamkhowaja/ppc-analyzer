from pathlib import Path
from app.analytics import metrics


def test_zero():
    values = metrics(dict(spend=0,sales=0,impressions=0,clicks=0,orders=0))
    assert all(values[k] is None for k in ("acos","roas","ctr","cpc"))


def test_dashboard(clients):
    admin, seller, password = clients
    url = "/api/analytics"
    def login(client, name):
        assert client.post("/api/login",json=dict(email=name+"@example.com",password=password)).is_success
    assert seller.get(url).status_code==401
    login(admin,"admin")
    assert admin.get(url).status_code==403
    login(seller,"seller")
    data = (Path(__file__).resolve().parents[2]/"sample-data/Demo.csv").read_bytes()
    for report in [data,data.replace(b"USD",b"EUR"),data.replace(b"2026-01",b"2026-02")]:
        assert seller.post("/api/uploads",files={"file":("sample.csv",report)}).is_success
    assert seller.get(url+"?segment=USD-7").json()["totals"]["orders"]==12
    result = seller.get(url+"?segment=USD-7&end=2026-01-07").json()
    assert result["totals"]==dict(spend=86.54,sales=239.94,clicks=126,orders=6,
        impressions=3366,acos=36.07,roas=2.77,ctr=3.74,cpc=0.69)
    assert result["terms"][0]["term"]=="blue insulated mug"
    assert seller.get(url+"?end=2026-01-06").json()["periods"]==[]
    assert seller.get(url+"?start=2026-02-01&end=2026-01-01").status_code==400
    admin.post("/api/accounts",json=dict(email="other@example.com",password=password))
    login(seller,"other")
    assert seller.get(url).json()=={"options":[]}

