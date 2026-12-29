"""Module 8: complaint and authority navigator (rules engine, no AI)."""
import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..complaints.catalog import BY_KEY, evaluate, public_catalog
from ..db import get_db
from ..deps import current_user
from ..documents.templates import TEMPLATES, blocks_to_text, validate
from ..models import Complaint, User, UserDocument
from ..ratelimit import rate_limit

router = APIRouter(prefix="/api/complaints", tags=["complaints"])


class GuideIn(BaseModel):
    category: str = Field(max_length=30)
    answers: dict[str, str] = Field(max_length=10)


def _evaluate(category: str, answers: dict):
    if category not in BY_KEY:
        raise HTTPException(404, "That type of problem isn't available.")
    try:
        return evaluate(category, answers)
    except ValueError as e:
        raise HTTPException(422, str(e))


@router.get("/catalog")
def catalog():
    return public_catalog()


@router.post("/guide", dependencies=[Depends(rate_limit("complaint-guide", 60, 600))])
def guide(body: GuideIn):
    return _evaluate(body.category, body.answers)


class SaveIn(GuideIn):
    applicant_name: str = Field(min_length=2, max_length=80)
    cnic: str
    phone: str
    address: str = Field(min_length=5, max_length=300)
    facts: str = Field(min_length=10, max_length=3000)
    enclosures: str | None = Field(default=None, max_length=300)
    authority_name: str = Field(min_length=3, max_length=200, description="The specific office or station")


def out(c: Complaint, full: bool = True) -> dict:
    d = {"id": str(c.id), "category": c.category, "label": BY_KEY[c.category].label if c.category in BY_KEY else c.category, "forum": c.forum, "needs_lawyer": c.needs_lawyer,
         "created_at": c.created_at, "progress": [sum(1 for s in c.steps if s["done"]), len(c.steps)]}
    if full:
        d.update(answers=c.answers, steps=c.steps, draft=c.draft)
    return d


@router.post("", status_code=201, dependencies=[Depends(rate_limit("complaint-save", 30, 3600))])
def save(body: SaveIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if db.scalar(select(func.count()).select_from(Complaint).where(Complaint.user_id == user.id)) >= 100:
        raise HTTPException(409, "You have saved the maximum number of guides. Delete some first.")
    r = _evaluate(body.category, body.answers)
    t = TEMPLATES["application"]
    data, errors = validate(t, {
        "date": date.today().isoformat(), "applicant_name": body.applicant_name, "cnic": body.cnic, "phone": body.phone, "address": body.address,
        "authority_designation": r["designation"], "authority_name": body.authority_name, "subject": r["subject"] or "Complaint",
        "facts": body.facts, "relief": r["relief"] or "Look into the matter and take action under the law.", "enclosures": body.enclosures or "",
    })
    if errors:
        raise HTTPException(422, detail={"message": "Check the highlighted fields.", "fields": errors})
    text = blocks_to_text(t.render(data))
    doc = UserDocument(user_id=user.id, source="generated", kind="application", title=f"{r['subject'] or 'Complaint'} – {body.applicant_name}"[:120], data=data, content=text)
    db.add(doc)
    c = Complaint(user_id=user.id, category=body.category, answers=r["answers"], forum=r["forum"], needs_lawyer=r["needs_lawyer"], draft=text, steps=r["steps"])
    db.add(c)
    db.flush()
    db.commit()
    return {**out(c), "document_id": str(doc.id), "evidence": r["evidence"], "lawyer_reasons": r["lawyer_reasons"]}


@router.get("")
def mine(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [out(c, False) for c in db.scalars(select(Complaint).where(Complaint.user_id == user.id).order_by(Complaint.created_at.desc()).limit(100))]


def _own(db, user, cid) -> Complaint:
    c = db.scalar(select(Complaint).where(Complaint.id == cid, Complaint.user_id == user.id))
    if not c:
        raise HTTPException(404, "We couldn't find that guide.")
    return c


@router.get("/{cid}")
def one(cid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = _own(db, user, cid)
    r = evaluate(c.category, c.answers) if c.category in BY_KEY else {}
    return {**out(c), "evidence": r.get("evidence", []), "lawyer_reasons": r.get("lawyer_reasons", []), "how": r.get("how"), "law": r.get("law", []), "time_limit": r.get("time_limit"), "alternates": r.get("alternates", []), "caveat": r.get("caveat"), "estimate": r.get("estimate")}


class StepIn(BaseModel):
    index: int = Field(ge=0, le=30)
    done: bool


@router.patch("/{cid}/steps")
def tick(cid: uuid.UUID, body: StepIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = _own(db, user, cid)
    if body.index >= len(c.steps):
        raise HTTPException(422, "No such step.")
    steps = [dict(s) for s in c.steps]
    steps[body.index]["done"] = body.done
    c.steps = steps  # reassign: JSONB changes aren't tracked in place
    db.commit()
    return out(c)


@router.delete("/{cid}", status_code=204)
def delete(cid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(_own(db, user, cid))
    db.commit()
