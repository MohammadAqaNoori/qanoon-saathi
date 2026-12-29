"""Module 9: administration. Every route requires the admin role; every change is written to the audit log."""
import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select, text, update
from sqlalchemy.orm import Session

from .. import audit
from ..config import get_settings
from ..db import get_db
from ..deps import admin_only
from ..ingest import analyse_text, load_manifest, read_text, save_act
from ..models import (
    Act, Appointment, AuditLog, Bookmark, Case, Chat, ChatMessage, Complaint, Judgment, LAW_CATEGORIES, LawyerProfile, RefreshToken, Section, User, UserDocument,
)
from ..notify import notify
from ..ratelimit import rate_limit

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(admin_only)])
now = lambda: datetime.now(timezone.utc)  # noqa: E731


# ------------------------------------------------------------------ analytics
@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    count = lambda col, *w: db.scalar(select(func.count()).select_from(col).where(*w))  # noqa: E731
    by = lambda col: {k: n for k, n in db.execute(select(col, func.count()).group_by(col))}  # noqa: E731
    signups = db.execute(text("""
        select d::date as day, count(u.id) from generate_series(current_date - 29, current_date, '1 day') d
        left join users u on u.created_at::date = d::date group by 1 order by 1""")).all()
    rated = db.execute(select(ChatMessage.rating, func.count()).where(ChatMessage.rating.is_not(None)).group_by(ChatMessage.rating)).all()
    popular = db.execute(select(Act.short_name, Section.section_no, Section.title, func.count(Bookmark.id).label("n")).join(Section, Section.id == Bookmark.section_id).join(Act, Act.id == Section.act_id).group_by(Act.short_name, Section.section_no, Section.title).order_by(text("n desc")).limit(8)).all()
    questions = db.execute(text("""
        select d::date, count(m.id) from generate_series(current_date - 29, current_date, '1 day') d
        left join chat_messages m on m.created_at::date = d::date and m.role = 'user' group by 1 order by 1""")).all()
    return {
        "popular_sections": [{"label": f"{a} {n}", "title": t, "saves": c} for a, n, t, c in popular],
        "questions": [{"day": d.isoformat(), "count": c} for d, c in questions],
        "users": by(User.role), "pending_lawyers": count(LawyerProfile, LawyerProfile.status == "pending"),
        "laws": {"acts": count(Act), "sections": count(Section), "judgments": count(Judgment)},
        "appointments": by(Appointment.status), "cases": count(Case), "documents": count(UserDocument),
        "complaints": by(Complaint.category), "chats": count(Chat), "messages": count(ChatMessage),
        "flagged_answers": count(ChatMessage, ChatMessage.flagged.is_(True)),
        "ratings": {("helpful" if r == 1 else "not_helpful"): n for r, n in rated},
        "signups": [{"day": d.isoformat(), "count": n} for d, n in signups],
    }


# ------------------------------------------------------------------ lawyer verification
@router.get("/lawyers")
def lawyers(status: Literal["pending", "approved", "rejected"] = "pending", db: Session = Depends(get_db)):
    rows = db.execute(select(LawyerProfile, User).join(User, User.id == LawyerProfile.user_id).where(LawyerProfile.status == status).order_by(LawyerProfile.created_at).limit(100)).all()
    return [{"id": str(u.id), "name": u.full_name, "email": u.email, "phone": u.phone, "bar_council": p.bar_council, "bar_council_no": p.bar_council_no, "city": p.city,
             "practice_areas": p.practice_areas, "experience_years": p.experience_years, "status": p.status, "rejection_reason": p.rejection_reason, "applied": p.created_at} for p, u in rows]


class Decision(BaseModel):
    decision: Literal["approve", "reject"]
    reason: str | None = Field(default=None, max_length=500)


@router.post("/lawyers/{uid}/decision")
def decide(uid: uuid.UUID, body: Decision, request: Request, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    if body.decision == "reject" and not (body.reason or "").strip():
        raise HTTPException(422, "Give the lawyer a reason so they can fix their application.")
    p = db.get(LawyerProfile, uid)
    u = db.get(User, uid)
    if not p or not u:
        raise HTTPException(404, "We couldn't find that lawyer.")
    p.status = "approved" if body.decision == "approve" else "rejected"
    p.rejection_reason = None if body.decision == "approve" else body.reason.strip()
    if body.decision == "approve":
        notify(db, u, "Your profile is verified", "You now appear in the lawyer directory. Publish your availability to start receiving requests.", "/app/availability")
    else:
        notify(db, u, "Your application needs changes", p.rejection_reason, "/app/lawyer-profile")
    audit.record(db, request, admin.id, f"lawyer.{body.decision}", f"user:{uid}", {"reason": p.rejection_reason})
    db.commit()
    return {"status": p.status}


# ------------------------------------------------------------------ users
@router.get("/users")
def users(q: str | None = Query(None, max_length=80), role: Literal["citizen", "lawyer", "admin"] | None = None, limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    stmt = select(User)
    if q and q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(User.email.ilike(like) | User.full_name.ilike(like))
    if role:
        stmt = stmt.where(User.role == role)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(User.created_at.desc()).limit(limit).offset(offset)).all()
    return {"total": total, "results": [{"id": str(u.id), "name": u.full_name, "email": u.email, "role": u.role, "is_active": u.is_active, "verified": u.email_verified, "joined": u.created_at} for u in rows]}


class UserPatch(BaseModel):
    is_active: bool | None = None
    make_admin: bool | None = Field(default=None, description="true promotes a citizen to admin; false demotes an admin to citizen")


@router.patch("/users/{uid}")
def patch_user(uid: uuid.UUID, body: UserPatch, request: Request, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    u = db.get(User, uid)
    if not u:
        raise HTTPException(404, "We couldn't find that user.")
    if u.id == admin.id:
        raise HTTPException(409, "You can't change your own account here.")
    if body.is_active is not None:
        u.is_active = body.is_active
        if not body.is_active:  # suspension also ends every session
            db.execute(update(RefreshToken).where(RefreshToken.user_id == u.id, RefreshToken.revoked_at.is_(None)).values(revoked_at=now()))
        audit.record(db, request, admin.id, "user.activate" if body.is_active else "user.suspend", f"user:{uid}")
    if body.make_admin is True:
        if u.role != "citizen":
            raise HTTPException(409, "Only citizen accounts can be made administrators.")
        u.role = "admin"
        audit.record(db, request, admin.id, "user.promote", f"user:{uid}")
    elif body.make_admin is False:
        if u.role != "admin":
            raise HTTPException(409, "That user is not an administrator.")
        u.role = "citizen"
        audit.record(db, request, admin.id, "user.demote", f"user:{uid}")
    db.commit()
    return {"id": str(u.id), "role": u.role, "is_active": u.is_active}


# ------------------------------------------------------------------ audit log
@router.get("/audit")
def audit_log(action: str | None = Query(None, max_length=60), limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    stmt = select(AuditLog, User.email).join(User, User.id == AuditLog.actor_id, isouter=True)
    if action:
        stmt = stmt.where(AuditLog.action.ilike(f"{action}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.execute(stmt.order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)).all()
    return {"total": total, "results": [{"id": str(a.id), "actor": e, "action": a.action, "target": a.target, "details": a.details, "ip": a.ip, "at": a.created_at} for a, e in rows]}


# ------------------------------------------------------------------ law library
@router.get("/laws")
def acts(db: Session = Depends(get_db)):
    rows = db.execute(select(Act, func.count(Section.id)).join(Section, Section.act_id == Act.id, isouter=True).group_by(Act.id).order_by(Act.category, Act.short_name)).all()
    return [{"id": str(a.id), "short_name": a.short_name, "title": a.title, "year": a.year, "category": a.category, "is_active": a.is_active, "version": a.version, "sections": n} for a, n in rows]


class ActPatch(BaseModel):
    is_active: bool | None = None
    title: str | None = Field(default=None, min_length=3, max_length=200)
    category: str | None = None


@router.patch("/laws/{aid}")
def patch_act(aid: uuid.UUID, body: ActPatch, request: Request, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    a = db.get(Act, aid)
    if not a:
        raise HTTPException(404, "We couldn't find that law.")
    ch = body.model_dump(exclude_none=True)
    if "category" in ch and ch["category"] not in LAW_CATEGORIES:
        raise HTTPException(422, "Unknown category.")
    for k, v in ch.items():
        setattr(a, k, v)
    audit.record(db, request, admin.id, "law.update", f"act:{aid}", ch)
    db.commit()
    return {"id": str(a.id), **ch}


async def _read_upload(file: UploadFile) -> str:
    limit = get_settings().max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "That file is too large.")
    name = (file.filename or "").lower()
    ext = "." + name.rsplit(".", 1)[-1] if "." in name else ""
    if ext not in (".txt", ".pdf", ".docx"):
        raise HTTPException(415, "Upload a text, PDF or Word file.")
    magic = {".pdf": b"%PDF", ".docx": b"PK\x03\x04"}
    if ext in magic and not data.startswith(magic[ext]):
        raise HTTPException(415, "That file doesn't look like a real " + ext[1:].upper() + " file.")
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as tmp:  # parsers want a path; the temp name is server-generated
        p = Path(tmp) / f"upload{ext}"
        p.write_bytes(data)
        text_ = read_text(p, ocr=False)
    if len(text_.strip()) < 500:
        raise HTTPException(422, "No readable text found. Scanned files need OCR; use the ingestion script with --ocr.")
    return text_


def _meta(short_name: str, title: str, year: int | None, category: str, filename: str) -> dict:
    if category not in LAW_CATEGORIES:
        raise HTTPException(422, "Unknown category.")
    return {"short_name": short_name.strip(), "title": title.strip(), "year": year, "category": category}


@router.post("/laws/preview", dependencies=[Depends(rate_limit("law-preview", 20, 3600))])
async def preview(file: UploadFile = File(...), short_name: str = Form(..., min_length=1, max_length=60), title: str = Form(..., min_length=3, max_length=200), year: int | None = Form(None), category: str = Form(...)):
    text_ = await _read_upload(file)
    meta = _meta(short_name, title, year, category, file.filename or "")
    secs, report = analyse_text(text_, next((m for m in load_manifest() if m["short_name"] == meta["short_name"]), meta) | {"short_name": meta["short_name"]})
    if not secs:
        raise HTTPException(422, report["skipped"])
    return {"report": report, "sample": [{"section_no": s.no, "title": s.title, "chapter": s.chapter, "body": s.body[:240]} for s in secs[:5]], "count": len(secs)}


@router.post("/laws/commit", status_code=201, dependencies=[Depends(rate_limit("law-commit", 20, 3600))])
async def commit(request: Request, file: UploadFile = File(...), short_name: str = Form(..., min_length=1, max_length=60), title: str = Form(..., min_length=3, max_length=200), year: int | None = Form(None), category: str = Form(...), admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    text_ = await _read_upload(file)
    meta = _meta(short_name, title, year, category, file.filename or "")
    manifest = next((m for m in load_manifest() if m["short_name"] == meta["short_name"]), {})
    secs, report = analyse_text(text_, {**manifest, **meta})
    if not secs:
        raise HTTPException(422, report["skipped"])
    n = save_act(db, meta, secs)
    audit.record(db, request, admin.id, "law.ingest", f"act:{meta['short_name']}", {"sections": n, "missing": report["missing_count"]})
    db.commit()
    return {"sections": n, "report": report}


# ------------------------------------------------------------------ answer review (chat feedback)
@router.get("/answers")
def answers(filter: Literal["flagged", "not_helpful"] = "flagged", limit: int = Query(30, ge=1, le=100), db: Session = Depends(get_db)):
    cond = ChatMessage.flagged.is_(True) if filter == "flagged" else ChatMessage.rating == -1
    rows = db.execute(select(ChatMessage).where(ChatMessage.role == "assistant", cond, ChatMessage.review_note.is_(None)).order_by(ChatMessage.created_at.desc()).limit(limit)).scalars().all()
    out = []
    for m in rows:
        q = db.scalar(select(ChatMessage.content).where(ChatMessage.chat_id == m.chat_id, ChatMessage.role == "user", ChatMessage.created_at <= m.created_at).order_by(ChatMessage.created_at.desc()).limit(1))
        out.append({"id": str(m.id), "question": q, "answer": m.content, "citations": m.citations, "rating": m.rating, "flagged": m.flagged, "at": m.created_at})
    return out


class Review(BaseModel):
    note: str = Field(min_length=3, max_length=1000)


@router.post("/answers/{mid}/review")
def review_answer(mid: uuid.UUID, body: Review, request: Request, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    m = db.get(ChatMessage, mid)
    if not m or m.role != "assistant":
        raise HTTPException(404, "We couldn't find that answer.")
    m.review_note, m.flagged = body.note.strip(), False
    audit.record(db, request, admin.id, "answer.review", f"message:{mid}", {"note": m.review_note})
    db.commit()
    return {"ok": True}
