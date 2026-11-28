import hashlib
import os
import secrets
import time
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
import jwt
from sqlalchemy import select, update, func
from sqlalchemy.exc import IntegrityError
from backend.app.db import STATE, engine, users, sessions, logs, audit, now

router = APIRouter(prefix="/api/auth")
hasher = PasswordHasher()


def signing_key():
    configured = os.environ.get("FRAUDSHIELD_SECRET")
    if configured:
        if len(configured) < 32:
            raise RuntimeError("Use at least 32 characters for FRAUDSHIELD_SECRET.")
        return configured
    path = STATE / "signing.key"
    if not path.exists():
        try:
            with os.fdopen(
                os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
            ) as f:
                f.write(secrets.token_hex(48))
        except FileExistsError:
            pass
    return path.read_text().strip()


KEY = signing_key()
DUMMY = hasher.hash(secrets.token_urlsafe(28))


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def password_ok(p):
    if (
        len(p) < 12
        or len(p) > 128
        or not any(c.isalpha() for c in p)
        or not any(c.isdigit() for c in p)
    ):
        raise HTTPException(422, "Use 12–128 characters with a letter and a number.")


def verify(h, p):
    try:
        return hasher.verify(h, p)
    except VerificationError:
        return False


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Form):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class Register(Login):
    name: str = Field(min_length=1, max_length=100, pattern=r".*\S.*")


class Change(Form):
    current: str = Field(max_length=128)
    password: str = Field(max_length=128)


class Profile(Form):
    name: str = Field(min_length=1, max_length=100, pattern=r".*\S.*")


def cookie(res, name, value, age):
    res.set_cookie(
        name,
        value,
        max_age=age,
        httponly=True,
        samesite="strict",
        secure=False,
        path="/",
    )


def issue(res, uid, sid):
    token = jwt.encode(
        {"sub": str(uid), "sid": sid, "typ": "access", "exp": int(time.time()) + 900},
        KEY,
        algorithm="HS256",
    )
    cookie(res, "fs_access", token, 900)


def current(req: Request):
    try:
        token = jwt.decode(
            req.cookies.get("fs_access", ""),
            KEY,
            algorithms=["HS256"],
            options={"require": ["sub", "sid", "exp", "typ"]},
        )
        if token["typ"] != "access":
            raise ValueError()
        with engine.connect() as c:
            row = (
                c.execute(
                    select(users, sessions.c.id.label("sid"))
                    .join(sessions)
                    .where(
                        sessions.c.id == token["sid"],
                        users.c.id == int(token["sub"]),
                        users.c.active.is_(True),
                        sessions.c.revoked.is_(False),
                        sessions.c.expires > time.time(),
                    )
                )
                .mappings()
                .first()
            )
            if row:
                return dict(row)
    except (ValueError, jwt.InvalidTokenError):
        pass
    raise HTTPException(401, "Sign in to continue.")


def analyst(u=Depends(current)):
    if u["role"] == "viewer":
        raise HTTPException(403, "Analyst access required.")
    return u


def admin(u=Depends(current)):
    if u["role"] != "admin":
        raise HTTPException(403, "Administrator access required.")
    return u


def public(u):
    return {k: u[k] for k in ["id", "name", "email", "role", "active"]}


@router.post("/register", status_code=201)
def register(f: Register):
    password_ok(f.password)
    try:
        with engine.begin() as c:
            uid = c.execute(
                users.insert().values(
                    name=f.name.strip(),
                    email=str(f.email).lower(),
                    password_hash=hasher.hash(f.password),
                    role="analyst",
                )
            ).inserted_primary_key[0]
            audit(c, uid, "register")
    except IntegrityError:
        raise HTTPException(409, "Email is already registered.")
    return {"registered": True}


@router.post("/login")
def login(f: Login, res: Response, req: Request):
    email = str(f.email).lower()
    key = digest((req.client.host if req.client else "local") + "|" + email)
    since = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()
    with engine.begin() as c:
        failures = c.scalar(
            select(func.count())
            .select_from(logs)
            .where(
                logs.c.resource == key,
                logs.c.status == "denied",
                logs.c.created > since,
            )
        )
        if failures >= 8:
            raise HTTPException(429, "Too many attempts. Try again in ten minutes.")
        u = c.execute(select(users).where(users.c.email == email)).mappings().first()
        good = verify(u["password_hash"] if u else DUMMY, f.password)
        if not good or not u or not u["active"]:
            audit(c, None, "login", key, "denied")
        else:
            sid = secrets.token_urlsafe(24)
            r = secrets.token_urlsafe(48)
            c.execute(
                sessions.insert().values(
                    id=sid,
                    user_id=u["id"],
                    refresh_hash=digest(r),
                    expires=int(time.time()) + 604800,
                )
            )
            cookie(res, "fs_refresh", sid + "." + r, 604800)
            issue(res, u["id"], sid)
            audit(c, u["id"], "login")
            return public(u)
    raise HTTPException(401, "Invalid email or password.")


@router.post("/refresh")
def refresh(req: Request, res: Response):
    sid, _, r = req.cookies.get("fs_refresh", "").partition(".")
    new = secrets.token_urlsafe(48)
    with engine.begin() as c:
        row = c.execute(
            update(sessions)
            .where(
                sessions.c.id == sid,
                sessions.c.refresh_hash == digest(r),
                sessions.c.revoked.is_(False),
                sessions.c.expires > time.time(),
                sessions.c.user_id.in_(
                    select(users.c.id).where(users.c.active.is_(True))
                ),
            )
            .values(refresh_hash=digest(new))
            .returning(sessions.c.user_id, sessions.c.expires)
        ).first()
        if not row:
            raise HTTPException(401, "Session expired. Sign in again.")
        cookie(
            res, "fs_refresh", sid + "." + new, max(1, row.expires - int(time.time()))
        )
        issue(res, row.user_id, sid)
    return {"refreshed": True}


@router.get("/me")
def me(u=Depends(current)):
    return public(u)


@router.post("/logout")
def logout(req: Request, res: Response):
    sid, _, r = req.cookies.get("fs_refresh", "").partition(".")
    with engine.begin() as c:
        uid = c.execute(
            update(sessions)
            .where(sessions.c.id == sid, sessions.c.refresh_hash == digest(r))
            .values(revoked=True)
            .returning(sessions.c.user_id)
        ).scalar()
        if uid:
            audit(c, uid, "logout")
    res.delete_cookie("fs_access")
    res.delete_cookie("fs_refresh")
    return {"signed_out": True}


@router.post("/change-password")
def change(f: Change, u=Depends(current)):
    password_ok(f.password)
    if not verify(u["password_hash"], f.current):
        raise HTTPException(400, "Current password is incorrect.")
    with engine.begin() as c:
        c.execute(
            update(users)
            .where(users.c.id == u["id"])
            .values(password_hash=hasher.hash(f.password), updated=now())
        )
        c.execute(
            update(sessions).where(sessions.c.user_id == u["id"]).values(revoked=True)
        )
        audit(c, u["id"], "password_change")
    return {"sign_in_again": True}


@router.patch("/profile")
def profile(f: Profile, u=Depends(current)):
    with engine.begin() as c:
        c.execute(
            update(users)
            .where(users.c.id == u["id"])
            .values(name=f.name.strip(), updated=now())
        )
    return {"updated": True}


@router.get("/sessions")
def list_sessions(u=Depends(current)):
    with engine.connect() as c:
        return [
            dict(id=r.id, created=r.created, current=r.id == u["sid"])
            for r in c.execute(
                select(sessions.c.id, sessions.c.created).where(
                    sessions.c.user_id == u["id"],
                    sessions.c.revoked.is_(False),
                    sessions.c.expires > time.time(),
                )
            )
        ]


@router.delete("/sessions/{sid}")
def revoke(sid: str, u=Depends(current)):
    with engine.begin() as c:
        c.execute(
            update(sessions)
            .where(sessions.c.user_id == u["id"], sessions.c.id == sid)
            .values(revoked=True)
        )
        audit(c, u["id"], "revoke_session")
    return {"revoked": True}
