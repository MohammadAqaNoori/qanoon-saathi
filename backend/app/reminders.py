"""Hearing reminders: runs hourly, notifies the owner and any lawyer the case is shared with."""
import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Case, CaseShare, Hearing, User
from .notify import notify

log = logging.getLogger("reminders")
PKT = ZoneInfo("Asia/Karachi")


def send_due_reminders(db: Session, today=None) -> int:
    """Remind about hearings today or tomorrow. Uses ix_hearings_due (partial index on reminded_at is null)."""
    today = today or datetime.now(PKT).date()
    rows = db.execute(
        select(Hearing, Case).join(Case, Case.id == Hearing.case_id)
        .where(Hearing.reminded_at.is_(None), Hearing.hearing_date >= today, Hearing.hearing_date <= today + timedelta(days=1))
        .with_for_update(of=Hearing, skip_locked=True)
    ).all()
    for h, c in rows:
        when = "today" if h.hearing_date == today else "tomorrow"
        people = {c.user_id} | set(db.scalars(select(CaseShare.lawyer_id).where(CaseShare.case_id == c.id, CaseShare.revoked_at.is_(None))))
        for u in db.scalars(select(User).where(User.id.in_(people))):
            notify(db, u, f"Hearing {when}", f"{c.title} ({c.court}, {c.case_no}) is listed {when}." + (f" Purpose: {h.purpose}" if h.purpose else ""), f"/app/cases/{c.id}")
        h.reminded_at = datetime.now(timezone.utc)
    db.commit()
    return len(rows)


def run_job():
    from .db import SessionLocal

    try:
        with SessionLocal() as db:
            n = send_due_reminders(db)
            if n:
                log.info("sent %s hearing reminders", n)
    except Exception:  # a failed run must never take the API down
        log.exception("reminder job failed")
