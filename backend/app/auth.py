import hashlib
from .preferences import log_event
import secrets
from typing import Literal

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from .database import settings

router = APIRouter(prefix="/api")
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe())
cookie = "ppc_session"
ttl = int(settings["SESSION_HOURS"]) * 3600
secure = settings["COOKIE_SECURE"].lower() == "true"


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class NewAccount(Login):
    password: str = Field(min_length=12, max_length=128)
    role: Literal["seller", "admin"] = "seller"


class Update(BaseModel):
    role: Literal["admin","seller"] | None = None
    active: bool | None = None
    password: str | None = Field(default=None, min_length=12, max_length=128)


def database(request: Request):
    with request.app.state.engine.begin() as db:
        yield db


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def current(request: Request, db=Depends(database)):
    user = db.execute(text("""
        SELECT a.id, a.email, a.role FROM accounts a JOIN sessions s ON a.id=s.account_id
        WHERE s.digest=:token AND a.active AND s.expires>now()
    """), {"token": digest(request.cookies.get(cookie, ""))}).mappings().first()
    if not user:
        raise HTTPException(401, "Sign in to continue.")
    return dict(user)


def admin(user=Depends(current)):
    if user["role"] != "admin":
        raise HTTPException(403, "Administrator access required.")
    return user


def create_account(db, data):
    try:
        db.execute(text("""
            INSERT INTO accounts(email,password_hash,role) VALUES(:email,:hashed,:role)
        """), dict(email=data.email.lower(), hashed=hasher.hash(data.password), role=data.role))
    except IntegrityError:
        raise HTTPException(409, "That email is already registered.")


@router.post("/login")
def login(data: Login, request: Request, response: Response, db=Depends(database)):
    email = data.email.lower()
    params = dict(email=email, source=request.client.host)
    # Reserve a slot before password verification, even if authentication fails.
    with request.app.state.engine.begin() as limits:
        limits.execute(text("LOCK TABLE login_attempts IN EXCLUSIVE MODE"))
        limits.execute(text("DELETE FROM login_attempts WHERE attempted < now()-interval '10 minutes'"))
        if limits.scalar(text("""
            SELECT count(*) FILTER (WHERE email=:email)>=6 OR
                   count(*) FILTER (WHERE source=:source)>=30 FROM login_attempts
        """), params):
            raise HTTPException(429, "Too many attempts. Try again in 10 minutes.")
        limits.execute(text("INSERT INTO login_attempts(source,email) VALUES(:source,:email)"), params)
    account = db.execute(text("SELECT * FROM accounts WHERE email=:email FOR UPDATE"),
                         params).mappings().first()
    try:
        hasher.verify(account["password_hash"] if account else dummy, data.password)
    except VerifyMismatchError:
        raise HTTPException(401, "Incorrect credentials or account disabled.")
    if not account or not account["active"]:
        raise HTTPException(401, "Incorrect credentials or account disabled.")
    db.execute(text("DELETE FROM login_attempts WHERE email=:email AND source=:source"), params)
    db.execute(text("DELETE FROM sessions WHERE expires<=now() OR digest=:old"),
               {"old": digest(request.cookies.get(cookie, ""))})
    token = secrets.token_urlsafe(32)
    db.execute(text("""INSERT INTO sessions(digest,account_id,expires)
                    VALUES(:token,:uid,now()+:ttl * interval '1 second')"""),
               dict(token=digest(token), uid=account["id"], ttl=ttl))
    log_event(db,account["id"],"Signed in")
    response.set_cookie(cookie, token, max_age=ttl, httponly=True, secure=secure, samesite="strict")
    return {key: account[key] for key in ("id", "email", "role")}


@router.get("/me")
def me(user=Depends(current)):
    return user


@router.post("/logout")
def logout(request: Request, response: Response, db=Depends(database)):
    db.execute(text("DELETE FROM sessions WHERE digest=:token"),
               {"token": digest(request.cookies.get(cookie, ""))})
    response.delete_cookie(cookie, httponly=True, secure=secure, samesite="strict")
    return {"ok": True}


@router.get("/accounts")
def accounts(user=Depends(admin), db=Depends(database)):
    return [dict(row) for row in db.execute(text(
        "SELECT id,email,role,active FROM accounts ORDER BY id")).mappings()]


@router.post("/accounts", status_code=201)
def register(data: NewAccount, user=Depends(admin), db=Depends(database)):
    create_account(db, data)
    log_event(db,user['id'],'Created '+data.role,data.email)
    return {"ok": True}


@router.patch("/accounts/{uid}")
def update(uid: int, data: Update, user=Depends(admin), db=Depends(database)):
    if uid == user["id"] and (data.active is not None or data.role is not None):
        raise HTTPException(400, "You cannot change your own access.")
    if data.role is None and data.active is None and not data.password:
        raise HTTPException(400, "Choose an action.")
    if not db.execute(text("""
        UPDATE accounts SET role=coalesce(:role,role),active=coalesce(:active,active),
        password_hash=coalesce(:hashed,password_hash) WHERE id=:uid
    """), dict(uid=uid, role=data.role, active=data.active,
               hashed=hasher.hash(data.password) if data.password else None)).rowcount:
        raise HTTPException(404, "Account not found.")
    target=db.scalar(text("SELECT email FROM accounts WHERE id=:uid"),dict(uid=uid))
    if data.role:
        log_event(db,user["id"],"Changed role to "+data.role,target)
    if data.password:
        log_event(db,user["id"],"Reset password",target)
    if data.active is not None:
        log_event(db,user["id"],"Activated" if data.active else "Suspended",target)
    db.execute(text("DELETE FROM sessions WHERE account_id=:uid"), {"uid": uid})
    return {"ok": True}

