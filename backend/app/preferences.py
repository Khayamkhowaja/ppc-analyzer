from sqlalchemy import text
from .database import settings


def preferences(db):
    row = db.execute(text("SELECT * FROM preferences WHERE id=1")).mappings().first()
    if row:
        return {**row, "spend":float(row["spend"])}
    return dict(name=settings["APP_NAME"], logo="", primary_color="#047857",
                background="#0a1e32",clicks=int(settings["RULE_CLICKS"]),
                spend=float(settings["RULE_SPEND"]))


def log_event(db, actor, action, subject=""):
    db.execute(text("""
        INSERT INTO activity(actor,action,subject) VALUES(:actor,:action,:subject)
    """), dict(actor=actor,action=action,subject=str(subject)))

