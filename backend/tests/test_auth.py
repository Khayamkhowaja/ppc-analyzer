import secrets
from app.auth import cookie
from app.database import settings

def test_access(clients):
    a, s, password = clients
    assert s.get("/api/me").status_code == 401
    assert s.post("/api/logout", headers={"Origin":"https://other.example"}).status_code == 403
    for client, role in [(a,"admin"),(s,"seller")]:
        res = client.post("/api/login",json=dict(email=role+"@example.com",password=password))
        assert res.status_code == 200
        assert "HttpOnly" in res.headers["set-cookie"]
        assert set(client.get("/api/me").json()) == {"email","id","role"}
        assert client.get("/api/me").json()["role"] == role
    assert s.get("/api/accounts").status_code == 403
    assert s.patch("/api/accounts/1",json={"active":False}).status_code == 403
    assert a.patch("/api/accounts/1",json={"active":False}).status_code == 400
    assert len(a.get("/api/accounts").json()) == 2
    assert a.post("/api/accounts",json=dict(email="new@example.com",password=password)).status_code == 201
    assert a.patch("/api/accounts/2",json={"active":False}).status_code == 200
    assert s.get("/api/me").status_code == 401
    login = dict(email="seller@example.com",password=password)
    assert s.post("/api/login",json=login).status_code == 401
    assert a.patch("/api/accounts/2",json={"active":True}).status_code == 200
    assert s.post("/api/login",json=login).status_code == 200
    assert a.patch("/api/accounts/2",json={"password":secrets.token_urlsafe()}).status_code == 200
    assert s.get("/api/me").status_code == 401
    assert s.post("/api/login",json=login).status_code == 401
    old = a.cookies.get(cookie)
    a.post("/api/logout")
    a.cookies.set(cookie,old)
    assert a.get("/api/me").status_code == 401


def test_limit(clients):
    a, _, _ = clients
    for code in [401]*6+[429]:
        assert a.post("/api/login",json=dict(email="admin@example.com",password="wrong")).status_code == code

