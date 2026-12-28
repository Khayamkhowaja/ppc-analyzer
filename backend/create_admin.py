from getpass import getpass

from pydantic import ValidationError
from sqlalchemy import text
from app.auth import NewAccount, create_account
from app.main import engine

with engine.begin() as db:
    db.execute(text("LOCK TABLE accounts IN EXCLUSIVE MODE"))
    if db.scalar(text("SELECT count(*) FROM accounts WHERE role='admin'")):
        raise SystemExit("An administrator already exists. Sign in to manage users.")
    email = input("Admin email: ").strip()
    password = getpass("Choose a password (12-128 characters, typing is hidden): ")
    if password != getpass("Confirm password: "):
        raise SystemExit("Passwords differ. Run setup again.")
    try:
        admin = NewAccount(email=email, password=password, role="admin")
    except ValidationError:
        raise SystemExit("Enter a valid email and 12-128 character password.")
    create_account(db, admin)
print("Administrator created. Sign in with your email and password.")
