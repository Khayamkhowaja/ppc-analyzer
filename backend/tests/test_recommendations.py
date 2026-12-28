from pathlib import Path


def test_rules(clients):
    admin,seller,password=clients
    url="/api/recommendations"
    def login(c,name):
        assert c.post("/api/login",json=dict(email=name+"@example.com",password=password)).is_success
    assert seller.get(url).status_code==401
    login(admin,"admin")
    assert admin.get(url).status_code==403
    login(seller,"seller")
    data=(Path(__file__).resolve().parents[2]/"sample-data/Demo.csv").read_bytes()
    def upload(report):
        assert seller.post("/api/uploads",files={"file":("demo.csv",report)}).is_success
    upload(data)
    result=seller.get(url+"?clicks=23&spend=19.8").json()
    assert result["wasted"]==result["potential"]==41.9
    assert [i["keyword"] for i in result["items"]]==["ceramic mug","coffee tumbler"]
    assert seller.get(url+"?clicks=24&spend=10").json()["potential"]==22.1
    assert seller.get(url+"?spend=23").json()["total"]==0
    assert seller.get(url+"?clicks=0").status_code==422
    upload(b"\n".join(data.splitlines()[:2]).replace(b"BROAD",b"EXACT",1).replace(b"blue insulated mug",b"CERAMIC MUG"))
    assert "ceramic mug" not in [i["keyword"] for i in seller.get(url+"?clicks=1&spend=0").json()["items"]]
    admin.post("/api/accounts",json=dict(email="other@example.com",password=password))
    login(seller,"other")
    assert seller.get(url).json()=={"options":{}}

