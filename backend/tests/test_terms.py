from pathlib import Path


def test_terms(clients):
    admin,seller,password=clients
    url="/api/terms"
    def login(c,name):
        assert c.post("/api/login",json=dict(email=name+"@example.com",password=password)).is_success
    assert seller.get(url).status_code==401
    login(admin,"admin")
    assert admin.get(url).status_code==403
    login(seller,"seller")
    data=(Path(__file__).resolve().parents[2]/"sample-data/Demo.csv").read_bytes()
    for report in (data,data.replace(b"2026-01",b"2026-02")):
        assert seller.post("/api/uploads",files={"file":("demo.csv",report)}).is_success
    def get(**p):
        return seller.get(url,params=p).json()
    assert get()["total"]==5
    assert get(q="BLUE")["items"][0]["spend"]==70.84
    assert get(q="%")["total"]==0
    assert get(match="BROAD",orders="zero",minimum=40)["total"]==1
    assert get(campaign="other")["total"]==0
    assert get(end="2026-01-07",size=1,page=2)["items"][0]["spend"]==22.1
    assert get(sort="spend",direction="asc")["items"][0]["spend"]==0
    assert get(sort="acos")["items"][-1]["acos"] is None
    assert seller.get(url,params=dict(sort="invalid")).status_code==400
    admin.post("/api/accounts",json=dict(email="other@example.com",password=password))
    login(seller,"other")
    assert get()["options"]=={}
    assert get()["items"]==[]

