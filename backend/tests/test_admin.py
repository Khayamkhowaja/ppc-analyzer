from pathlib import Path


def test_management(clients):
    admin,seller,password=clients
    for c,role in [(admin,"admin"),(seller,"seller")]:
        assert c.post("/api/login",json=dict(email=role+"@example.com",password=password)).is_success
    path="/api/admin/settings"
    history="/api/admin/history"
    data=admin.get(path).json()
    assert seller.get(path).status_code==seller.put(path,json=data).status_code==403
    assert seller.get(history).status_code==403
    assert admin.put(path,json=dict(data,logo="bad")).status_code==400
    assert admin.put(path,json=dict(data,clicks=25,name="Example")).is_success
    assert seller.get("/api/branding").json()["name"]=="Example"
    sample=(Path(__file__).resolve().parents[2]/"sample-data/Demo.csv").read_bytes()
    for content in [sample,b"invalid"]:
        seller.post("/api/uploads",files={"file":("demo.csv",content)})
    assert seller.get("/api/recommendations").json()["total"]==1
    assert admin.get(history).json()["imported"]==1
    assert len(admin.get(history+"?view=Errors").json()["items"])==1
    assert admin.patch("/api/accounts/1",json={"role":"seller"}).status_code==400
    assert admin.patch("/api/accounts/2",json={"role":"admin"}).is_success
    assert seller.get("/api/me").status_code==401
    activity=admin.get(history+"?view=Activity").json()["items"]
    assert "admin" in activity[0]["title"]
    assert password not in str(activity)

