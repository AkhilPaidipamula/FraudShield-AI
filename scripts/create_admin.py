import argparse, getpass
from sqlalchemy import select
from backend.app.db import migrate, engine, users, sessions, audit, now
from backend.app.auth import hasher, password_ok, Register


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--email", required=True)
    p.add_argument("--recover", action="store_true")
    args = p.parse_args()
    pw = getpass.getpass("New administrator password: ")
    password_ok(pw)
    if pw != getpass.getpass("Confirm password: "):
        raise SystemExit("Passwords differ.")
    form = Register(name="Local administrator", email=args.email, password=pw)
    email = str(form.email).lower()
    migrate()
    with engine.begin() as c:
        user = c.execute(select(users).where(users.c.email == email)).mappings().first()
        if user:
            if not args.recover:
                raise SystemExit(
                    "Email exists. Use --recover explicitly for a local reset."
                )
            uid = user["id"]
            c.execute(
                users.update()
                .where(users.c.id == uid)
                .values(
                    role="admin",
                    active=True,
                    password_hash=hasher.hash(pw),
                    updated=now(),
                )
            )
            c.execute(
                sessions.update().where(sessions.c.user_id == uid).values(revoked=True)
            )
        else:
            uid = c.execute(
                users.insert().values(
                    name=form.name,
                    email=email,
                    role="admin",
                    password_hash=hasher.hash(pw),
                )
            ).inserted_primary_key[0]
        audit(c, uid, "local_admin_recovery" if args.recover else "local_admin_create")
    print("Administrator ready.")


if __name__ == "__main__":
    main()
