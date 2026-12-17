"""Module 5: lawyer directory, availability, appointments, reviews and notifications."""
import uuid
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import citizen_only, current_user, lawyer_only
from ..models import Act, Appointment, AvailabilitySlot, LawyerProfile, Notification, Review, Section, User
from ..notify import notify
from ..ratelimit import rate_limit

router = APIRouter(prefix="/api", tags=["lawyers"])
PKT = ZoneInfo("Asia/Karachi")
PRACTICE_AREAS = {"criminal", "family", "property", "labour", "cyber", "consumer", "commercial", "civil", "tax", "corporate", "immigration", "constitutional"}


def now() -> datetime:
    return datetime.now(timezone.utc)


# ------------------------------------------------------------------ directory
def card(p: LawyerProfile, u: User) -> dict:
    return {
        "id": str(u.id), "name": u.full_name, "city": p.city, "practice_areas": p.practice_areas, "languages": p.languages,
        "experience_years": p.experience_years, "bio": p.bio, "fee_note": p.fee_note,
        "rating_avg": float(p.rating_avg), "rating_count": p.rating_count,
    }


@router.get("/lawyers")
def directory(
    city: str | None = Query(None, max_length=60), area: str | None = Query(None, max_length=30), language: str | None = Query(None, max_length=30),
    min_experience: int = Query(0, ge=0, le=60), sort: Literal["rating", "experience", "name"] = "rating",
    limit: int = Query(20, ge=1, le=50), offset: int = Query(0, ge=0), db: Session = Depends(get_db),
):
    q = select(LawyerProfile, User).join(User, User.id == LawyerProfile.user_id).where(LawyerProfile.status == "approved", User.is_active)
    if city:
        q = q.where(func.lower(LawyerProfile.city) == city.lower())
    if area:
        q = q.where(LawyerProfile.practice_areas.any(area.lower()))
    if language:
        q = q.where(func.lower(func.array_to_string(LawyerProfile.languages, ",")).contains(language.lower()))
    if min_experience:
        q = q.where(LawyerProfile.experience_years >= min_experience)
    order = {"rating": [LawyerProfile.rating_avg.desc(), LawyerProfile.rating_count.desc()], "experience": [LawyerProfile.experience_years.desc()], "name": [User.full_name]}[sort]
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    rows = db.execute(q.order_by(*order, User.full_name).limit(limit).offset(offset)).all()
    return {"total": total, "results": [card(p, u) for p, u in rows]}


def _approved(db: Session, lawyer_id: uuid.UUID):
    row = db.execute(select(LawyerProfile, User).join(User, User.id == LawyerProfile.user_id).where(LawyerProfile.user_id == lawyer_id, LawyerProfile.status == "approved", User.is_active)).first()
    if not row:
        raise HTTPException(404, "We couldn't find that lawyer.")
    return row


def _free_slots(db: Session, lawyer_id: uuid.UUID, days: int = 28):
    live = select(Appointment.slot_id).where(Appointment.status.in_(("pending", "confirmed")))
    return db.scalars(
        select(AvailabilitySlot).where(AvailabilitySlot.lawyer_id == lawyer_id, AvailabilitySlot.starts_at > now() + timedelta(hours=1), AvailabilitySlot.starts_at < now() + timedelta(days=days), AvailabilitySlot.id.not_in(live)).order_by(AvailabilitySlot.starts_at).limit(200)
    ).all()


def slot_out(s: AvailabilitySlot) -> dict:
    return {"id": str(s.id), "starts_at": s.starts_at, "ends_at": s.ends_at}


@router.get("/lawyers/{lawyer_id}")
def lawyer_detail(lawyer_id: uuid.UUID, db: Session = Depends(get_db)):
    p, u = _approved(db, lawyer_id)
    reviews = db.execute(select(Review, User.full_name).join(User, User.id == Review.citizen_id).where(Review.lawyer_id == lawyer_id).order_by(Review.created_at.desc()).limit(10)).all()
    return {
        **card(p, u), "bar_council": p.bar_council,
        "slots": [slot_out(s) for s in _free_slots(db, lawyer_id)],
        "reviews": [{"rating": r.rating, "comment": r.comment, "author": n.split()[0] + (" " + n.split()[-1][0] + "." if len(n.split()) > 1 else ""), "created_at": r.created_at} for r, n in reviews],
    }


# ------------------------------------------------------------------ lawyer self-service
class ProfileIn(BaseModel):
    city: str = Field(min_length=2, max_length=60)
    practice_areas: list[str] = Field(min_length=1, max_length=8)
    languages: list[str] = Field(min_length=1, max_length=6)
    experience_years: int = Field(ge=0, le=60)
    bio: str | None = Field(default=None, max_length=1500)
    fee_note: str | None = Field(default=None, max_length=200)

    @field_validator("practice_areas")
    @classmethod
    def _areas(cls, v):
        bad = [a for a in v if a.lower() not in PRACTICE_AREAS]
        if bad:
            raise ValueError(f"Unknown practice area: {bad[0]}")
        return [a.lower() for a in v]


def _profile(db: Session, user: User) -> LawyerProfile:
    p = db.get(LawyerProfile, user.id)
    if not p:
        raise HTTPException(404, "No lawyer profile found for this account.")
    return p


def own_profile_out(p: LawyerProfile, u: User) -> dict:
    return {**card(p, u), "status": p.status, "rejection_reason": p.rejection_reason, "bar_council": p.bar_council, "bar_council_no": p.bar_council_no}


@router.get("/lawyer/profile")
def my_profile(user: User = Depends(lawyer_only), db: Session = Depends(get_db)):
    return own_profile_out(_profile(db, user), user)


@router.put("/lawyer/profile")
def update_profile(body: ProfileIn, user: User = Depends(lawyer_only), db: Session = Depends(get_db)):
    p = _profile(db, user)
    for k, v in body.model_dump().items():  # allowlisted by ProfileIn: status and ratings can't be set here
        setattr(p, k, v)
    db.commit()
    return own_profile_out(p, user)


class GenerateSlots(BaseModel):
    start_date: date
    end_date: date
    weekdays: list[int] = Field(min_length=1, max_length=7)
    start_time: time
    end_time: time
    slot_minutes: int = Field(ge=15, le=120)


@router.post("/lawyer/slots", status_code=201)
def generate_slots(body: GenerateSlots, user: User = Depends(lawyer_only), db: Session = Depends(get_db)):
    if any(d < 0 or d > 6 for d in body.weekdays):
        raise HTTPException(422, "Weekdays must be 0 (Monday) to 6 (Sunday).")
    if body.end_time <= body.start_time:
        raise HTTPException(422, "The end time must be after the start time.")
    if body.end_date < body.start_date or (body.end_date - body.start_date).days > 56:
        raise HTTPException(422, "Choose a date range of up to 8 weeks.")
    if body.start_date < datetime.now(PKT).date():
        raise HTTPException(422, "Slots can't start in the past.")
    rows, day = [], body.start_date
    while day <= body.end_date:
        if day.weekday() in body.weekdays:
            t = datetime.combine(day, body.start_time, PKT)
            end = datetime.combine(day, body.end_time, PKT)
            while t + timedelta(minutes=body.slot_minutes) <= end:
                rows.append({"lawyer_id": user.id, "starts_at": t.astimezone(timezone.utc), "ends_at": (t + timedelta(minutes=body.slot_minutes)).astimezone(timezone.utc)})
                t += timedelta(minutes=body.slot_minutes)
        day += timedelta(days=1)
    if not rows:
        raise HTTPException(422, "No slots fit that range.")
    if len(rows) > 400:
        raise HTTPException(422, "That would create more than 400 slots. Narrow the range.")
    result = db.execute(pg_insert(AvailabilitySlot).values(rows).on_conflict_do_nothing(index_elements=["lawyer_id", "starts_at"]).returning(AvailabilitySlot.id))
    db.commit()
    return {"created": len(result.all()), "requested": len(rows)}


@router.get("/lawyer/slots")
def my_slots(user: User = Depends(lawyer_only), db: Session = Depends(get_db)):
    live = {a.slot_id: a for a in db.scalars(select(Appointment).where(Appointment.lawyer_id == user.id, Appointment.status.in_(("pending", "confirmed"))))}
    slots = db.scalars(select(AvailabilitySlot).where(AvailabilitySlot.lawyer_id == user.id, AvailabilitySlot.starts_at > now() - timedelta(hours=1)).order_by(AvailabilitySlot.starts_at).limit(500)).all()
    return [{**slot_out(s), "booked": s.id in live, "appointment_id": str(live[s.id].id) if s.id in live else None} for s in slots]


@router.delete("/lawyer/slots/{slot_id}", status_code=204)
def delete_slot(slot_id: uuid.UUID, user: User = Depends(lawyer_only), db: Session = Depends(get_db)):
    slot = db.scalar(select(AvailabilitySlot).where(AvailabilitySlot.id == slot_id, AvailabilitySlot.lawyer_id == user.id))
    if not slot:
        raise HTTPException(404, "We couldn't find that slot.")
    if db.scalar(select(Appointment.id).where(Appointment.slot_id == slot.id, Appointment.status.in_(("pending", "confirmed")))):
        raise HTTPException(409, "This slot has a booking. Decline or cancel the appointment first.")
    db.delete(slot)  # past appointments keep their history via ON DELETE CASCADE only for their own slot rows
    db.commit()


# ------------------------------------------------------------------ appointments
class BookIn(BaseModel):
    slot_id: uuid.UUID
    issue_summary: str = Field(min_length=10, max_length=3000)
    section_ids: list[uuid.UUID] = Field(default_factory=list, max_length=10)


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)


class ActionIn(BaseModel):
    action: Literal["confirm", "decline", "complete", "cancel", "reschedule"]
    note: str | None = Field(default=None, max_length=500)
    new_slot_id: uuid.UUID | None = None


def appt_out(a: Appointment, slot: AvailabilitySlot, other: User, viewer: User, review: Review | None = None) -> dict:
    return {
        "id": str(a.id), "status": a.status, "issue_summary": a.issue_summary, "lawyer_note": a.lawyer_note, "shared_sections": a.shared_sections,
        "starts_at": slot.starts_at, "ends_at": slot.ends_at, "created_at": a.created_at,
        "with": {"id": str(other.id), "name": other.full_name}, "as": "citizen" if a.citizen_id == viewer.id else "lawyer",
        "review": {"rating": review.rating, "comment": review.comment} if review else None,
    }


@router.post("/appointments", status_code=201, dependencies=[Depends(rate_limit("book", 20, 3600))])
def book(body: BookIn, user: User = Depends(citizen_only), db: Session = Depends(get_db)):
    slot = db.get(AvailabilitySlot, body.slot_id)
    if not slot or slot.starts_at <= now() + timedelta(hours=1):
        raise HTTPException(404, "That time is no longer available.")
    _, lawyer = _approved(db, slot.lawyer_id)
    shared = []
    if body.section_ids:
        rows = db.execute(select(Section, Act).join(Act).where(Section.id.in_(body.section_ids))).all()
        shared = [{"id": str(s.id), "label": f"{a.short_name} {s.section_no}", "title": s.title} for s, a in rows]
    appt = Appointment(slot_id=slot.id, citizen_id=user.id, lawyer_id=slot.lawyer_id, issue_summary=body.issue_summary.strip(), shared_sections=shared)
    db.add(appt)
    try:
        db.flush()  # the partial unique index on slot_id is what stops two people booking the same slot
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Someone just booked that time. Please pick another slot.")
    when = slot.starts_at.astimezone(PKT).strftime("%a %d %b, %I:%M %p")
    notify(db, lawyer, "New consultation request", f"{user.full_name} asked for {when}.", "/app/appointments")
    notify(db, user, "Request sent", f"Your request for {when} was sent to {lawyer.full_name}.", "/app/appointments")
    db.commit()
    return appt_out(appt, slot, lawyer, user)


@router.get("/appointments")
def my_appointments(status: str | None = Query(None, max_length=20), user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role not in ("citizen", "lawyer"):
        raise HTTPException(403, "You don't have access to this page.")
    col = Appointment.citizen_id if user.role == "citizen" else Appointment.lawyer_id
    other_id = Appointment.lawyer_id if user.role == "citizen" else Appointment.citizen_id
    q = select(Appointment, AvailabilitySlot, User, Review).join(AvailabilitySlot, AvailabilitySlot.id == Appointment.slot_id).join(User, User.id == other_id).join(Review, Review.appointment_id == Appointment.id, isouter=True).where(col == user.id)
    if status:
        q = q.where(Appointment.status == status)
    rows = db.execute(q.order_by(AvailabilitySlot.starts_at.desc()).limit(100)).all()
    return [appt_out(a, s, o, user, r) for a, s, o, r in rows]


def _mine(db: Session, user: User, appt_id: uuid.UUID) -> Appointment:
    a = db.scalar(select(Appointment).where(Appointment.id == appt_id, or_(Appointment.citizen_id == user.id, Appointment.lawyer_id == user.id)).with_for_update())
    if not a:
        raise HTTPException(404, "We couldn't find that appointment.")
    return a


TRANSITIONS = {  # (role, action) -> (allowed current statuses, new status)
    ("lawyer", "confirm"): ({"pending"}, "confirmed"),
    ("lawyer", "decline"): ({"pending"}, "declined"),
    ("lawyer", "complete"): ({"confirmed"}, "completed"),
    ("lawyer", "cancel"): ({"confirmed"}, "cancelled"),
    ("citizen", "cancel"): ({"pending", "confirmed"}, "cancelled"),
}
VERB = {"confirmed": "confirmed", "declined": "declined", "completed": "marked as completed", "cancelled": "cancelled"}


@router.patch("/appointments/{appt_id}")
def act_on_appointment(appt_id: uuid.UUID, body: ActionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    appt = _mine(db, user, appt_id)
    role = "citizen" if appt.citizen_id == user.id else "lawyer"
    slot = db.get(AvailabilitySlot, appt.slot_id)
    other = db.get(User, appt.lawyer_id if role == "citizen" else appt.citizen_id)

    if body.action == "reschedule":
        if role != "lawyer" or appt.status not in ("pending", "confirmed"):
            raise HTTPException(409, "This appointment can't be rescheduled.")
        new = db.scalar(select(AvailabilitySlot).where(AvailabilitySlot.id == body.new_slot_id, AvailabilitySlot.lawyer_id == user.id)) if body.new_slot_id else None
        if not new or new.starts_at <= now():
            raise HTTPException(422, "Choose one of your own future slots.")
        old_slot = slot
        appt.slot_id = new.id
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "That slot is already booked.")
        appt.status, appt.lawyer_note = "confirmed", body.note
        when = new.starts_at.astimezone(PKT).strftime("%a %d %b, %I:%M %p")
        notify(db, other, "Appointment moved", f"{user.full_name} moved your consultation to {when}." + (f" Note: {body.note}" if body.note else ""), "/app/appointments")
        db.commit()
        return appt_out(appt, new, other, user)

    rule = TRANSITIONS.get((role, body.action))
    if not rule or appt.status not in rule[0]:
        raise HTTPException(409, f"You can't {body.action} an appointment that is {appt.status}.")
    if body.action == "complete" and slot.starts_at > now():
        raise HTTPException(409, "You can mark it completed after the consultation time.")
    appt.status = rule[1]
    if body.note and role == "lawyer":
        appt.lawyer_note = body.note
    when = slot.starts_at.astimezone(PKT).strftime("%a %d %b, %I:%M %p")
    notify(db, other, f"Appointment {VERB[appt.status]}", f"{user.full_name} {VERB[appt.status]} the consultation on {when}." + (f" Note: {body.note}" if body.note and role == "lawyer" else ""), "/app/appointments")
    db.commit()
    return appt_out(appt, slot, other, user)


@router.post("/appointments/{appt_id}/review", status_code=201)
def review(appt_id: uuid.UUID, body: ReviewIn, user: User = Depends(citizen_only), db: Session = Depends(get_db)):
    appt = db.scalar(select(Appointment).where(Appointment.id == appt_id, Appointment.citizen_id == user.id))
    if not appt:
        raise HTTPException(404, "We couldn't find that appointment.")
    if appt.status != "completed":
        raise HTTPException(409, "You can review a consultation after it is completed.")
    db.add(Review(appointment_id=appt.id, citizen_id=user.id, lawyer_id=appt.lawyer_id, rating=body.rating, comment=(body.comment or None)))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "You already reviewed this consultation.")
    avg, n = db.execute(select(func.avg(Review.rating), func.count()).where(Review.lawyer_id == appt.lawyer_id)).one()
    prof = db.get(LawyerProfile, appt.lawyer_id)
    prof.rating_avg, prof.rating_count = round(float(avg), 2), n
    notify(db, db.get(User, appt.lawyer_id), "New review", f"{user.full_name.split()[0]} rated your consultation {body.rating} out of 5.", "/app/lawyer-profile", email=False)
    db.commit()
    return {"rating": body.rating, "comment": body.comment}


# ------------------------------------------------------------------ notifications
@router.get("/notifications")
def notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(50)).all()
    unread = db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == user.id, Notification.read_at.is_(None)))
    return {"unread": unread, "items": [{"id": str(n.id), "title": n.title, "body": n.body, "link": n.link, "read": n.read_at is not None, "created_at": n.created_at} for n in rows]}


@router.post("/notifications/read-all", status_code=204)
def read_all(user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == user.id, Notification.read_at.is_(None)).update({"read_at": now()})
    db.commit()


@router.post("/notifications/{nid}/read", status_code=204)
def read_one(nid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    n = db.scalar(select(Notification).where(Notification.id == nid, Notification.user_id == user.id))
    if not n:
        raise HTTPException(404, "We couldn't find that notification.")
    n.read_at = n.read_at or now()
    db.commit()
