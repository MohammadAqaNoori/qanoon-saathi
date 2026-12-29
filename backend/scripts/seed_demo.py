#!/usr/bin/env python3
"""Fill a fresh database with a demo: users, lawyers with availability, sample judgments, a case and an appointment.

    python scripts/seed_demo.py                 # demo accounts + rights content + sample data
    python scripts/seed_demo.py --laws ./laws   # also ingest the statutes found in that folder

Safe to run more than once. Everything it creates is fictional; judgments are labelled "[Sample]".
All demo accounts share the password printed at the end. Never run this against a real deployment.
"""
import argparse
import subprocess
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.content.rights import load as load_rights  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.judgments import link_sections  # noqa: E402
from app.models import Appointment, AvailabilitySlot, Case, Complaint, Hearing, Judgment, JudgmentSection, LawyerProfile, Notification, User  # noqa: E402
from app.security import hash_password  # noqa: E402

PASSWORD = "DemoPass#2026"
PKT = ZoneInfo("Asia/Karachi")

USERS = [
    ("admin@qanoon.demo", "Hina Siddiqui (admin)", "admin"),
    ("citizen@qanoon.demo", "Ali Raza", "citizen"),
    ("citizen2@qanoon.demo", "Maryam Tariq", "citizen"),
    ("sara@qanoon.demo", "Sara Ahmed", "lawyer"),
    ("bilal@qanoon.demo", "Bilal Chaudhry", "lawyer"),
]
LAWYERS = {
    "sara@qanoon.demo": dict(bar_council="Punjab Bar Council", bar_council_no="PBC-DEMO-1001", city="Lahore", practice_areas=["family", "property", "civil"], languages=["Urdu", "English", "Punjabi"], experience_years=9,
                             bio="Family and property disputes, with a focus on maintenance, custody and inheritance. (Fictional demo profile.)", fee_note="First 20 minutes free, then Rs. 5,000 per hour"),
    "bilal@qanoon.demo": dict(bar_council="Islamabad Bar Council", bar_council_no="IBC-DEMO-2002", city="Islamabad", practice_areas=["criminal", "cyber", "constitutional"], languages=["Urdu", "English"], experience_years=14,
                              bio="Bail, criminal defence and cyber crime matters before the Islamabad High Court. (Fictional demo profile.)", fee_note="Consultation Rs. 7,500"),
}

SAMPLES = [
    dict(citation="SAMPLE-2024-001", title="[Sample] Ahmed v. The State (fictional)", court="Lahore High Court", year=2024, bench="Fictional bench",
         principle="Bail is the rule and refusal the exception, even in non-bailable offences, where the prosecution shows no reasonable grounds of guilt.",
         facts="The petitioner was arrested on a complaint of cheque dishonour and was refused bail by the trial court. (Invented facts for demonstration.)",
         issue="Whether bail should be granted where further inquiry into guilt is needed.", decision="Bail granted on furnishing surety bonds.",
         body="This is a fictional sample judgment created to demonstrate the judgment library. The petitioner sought bail after arrest. Under section 497 of the Code of Criminal Procedure the court may release an accused on bail in a non-bailable offence where there are no reasonable grounds for believing he is guilty. The court observed that section 497 CrPC is to be applied with the principle that grant of bail is the rule. The petition is allowed. This text is invented and has no legal authority."),
    dict(citation="SAMPLE-2023-014", title="[Sample] Bibi v. Khan (fictional)", court="Supreme Court", year=2023, bench="Fictional bench",
         principle="A court deciding a family dispute must give the parties a fair hearing before passing an order. (Invented principle for demonstration.)",
         facts="A wife claimed unpaid maintenance in the Family Court. (Invented facts for demonstration.)", issue="Whether an order passed without notice is valid.", decision="Order set aside; matter remitted.",
         body="This is a fictional sample judgment created to demonstrate the judgment library. Article 10-A of the Constitution guarantees a right to a fair trial and due process. The court held that an order passed without notice to the affected party offends Article 10-A and cannot stand. The case is remitted to the Family Court for a fresh decision. This text is invented and has no legal authority."),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--laws", type=Path, help="folder of statutes to ingest first")
    args = ap.parse_args()
    if get_settings().env == "production":
        print("Refusing to seed demo data when ENV=production.")
        return 1
    if args.laws:
        subprocess.run([sys.executable, str(Path(__file__).with_name("ingest_laws.py")), str(args.laws)], check=True)

    with SessionLocal() as db:
        ids = {}
        for email, name, role in USERS:
            u = db.scalar(select(User).where(User.email == email))
            if not u:
                u = User(email=email, full_name=name, role=role, password_hash=hash_password(PASSWORD), email_verified=True)
                db.add(u)
                db.flush()
                if role == "lawyer":
                    db.add(LawyerProfile(user_id=u.id, status="approved", **LAWYERS[email]))
            ids[email] = u
        db.commit()

        # Availability: weekdays 10:00-13:00 in 30-minute slots for the next two weeks.
        start = datetime.now(PKT).date() + timedelta(days=1)
        for email in LAWYERS:
            for d in range(14):
                day = start + timedelta(days=d)
                if day.weekday() > 4:
                    continue
                t = datetime.combine(day, time(10, 0), PKT)
                while t.hour < 13:
                    exists = db.scalar(select(AvailabilitySlot.id).where(AvailabilitySlot.lawyer_id == ids[email].id, AvailabilitySlot.starts_at == t.astimezone(timezone.utc)))
                    if not exists:
                        db.add(AvailabilitySlot(lawyer_id=ids[email].id, starts_at=t.astimezone(timezone.utc), ends_at=(t + timedelta(minutes=30)).astimezone(timezone.utc)))
                    t += timedelta(minutes=30)
        db.commit()

        for s in SAMPLES:
            if not db.scalar(select(Judgment.id).where(Judgment.citation == s["citation"])):
                j = Judgment(**s)
                db.add(j)
                db.flush()
                for sid in link_sections(db, f"{s['title']} {s['body']}"):
                    db.add(JudgmentSection(judgment_id=j.id, section_id=sid))
        db.commit()

        citizen = ids["citizen@qanoon.demo"]
        if not db.scalar(select(Case.id).where(Case.user_id == citizen.id)):
            c = Case(user_id=citizen.id, title="Recovery of rent from former tenant (sample)", court="Civil Court, Lahore", case_no="CS 214/2026", case_type="civil", parties="Raza v. Malik", status="open")
            db.add(c)
            db.flush()
            today = date.today()
            db.add_all([Hearing(case_id=c.id, hearing_date=today - timedelta(days=30), purpose="Filing and summons", outcome="Defendant served; next date fixed."),
                        Hearing(case_id=c.id, hearing_date=today - timedelta(days=8), purpose="Written statement", outcome="Adjourned; defendant sought time."),
                        Hearing(case_id=c.id, hearing_date=today + timedelta(days=6), purpose="Framing of issues")])
        if not db.scalar(select(Appointment.id).where(Appointment.citizen_id == citizen.id)):
            slot = db.scalar(select(AvailabilitySlot).where(AvailabilitySlot.lawyer_id == ids["sara@qanoon.demo"].id).order_by(AvailabilitySlot.starts_at))
            if slot:
                db.add(Appointment(slot_id=slot.id, citizen_id=citizen.id, lawyer_id=slot.lawyer_id, issue_summary="My former tenant has not paid the last three months of rent and has left the property. I want to know how to recover it.", status="pending"))
                db.add(Notification(user_id=slot.lawyer_id, title="New consultation request", body="Ali Raza asked for a consultation.", link="/app/appointments"))
        db.commit()
        print("rights content:", load_rights(db))

    print(f"\nDemo accounts (password for all: {PASSWORD})")
    for email, name, role in USERS:
        print(f"  {role:8} {email:24} {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
