"""Module 6: case tracker. Owners manage their cases; a lawyer sees only what has been shared with them."""
import os
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from .. import audit
from ..cases.guidance import guide
from ..config import get_settings
from ..db import get_db
from ..deps import current_user
from ..models import Case, CaseFile, CaseShare, Hearing, LawyerProfile, User
from ..notify import notify
from ..ratelimit import rate_limit

router = APIRouter(prefix="/api/cases", tags=["cases"])
PKT = ZoneInfo("Asia/Karachi")
CASE_TYPES = ("criminal", "civil", "family", "property", "labour", "other")
STATUSES = ("open", "stayed", "decided", "closed")
MAX_FILES_PER_CASE = 25
# extension -> (magic prefix, content type). Stored names never use the client's name or extension.
FILE_TYPES = {
    ".pdf": (b"%PDF", "application/pdf"),
    ".png": (b"\x89PNG\r\n\x1a\n", "image/png"),
    ".jpg": (b"\xff\xd8\xff", "image/jpeg"),
    ".jpeg": (b"\xff\xd8\xff", "image/jpeg"),
    ".docx": (b"PK\x03\x04", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
}


def _store_dir() -> Path:
    p = Path(get_settings().upload_dir).resolve() / "cases"
    p.mkdir(parents=True, exist_ok=True)
    return p


# ------------------------------------------------------------------ access
def _access(db: Session, user: User, case_id: uuid.UUID, need: Literal["view", "edit", "owner"] = "view") -> tuple[Case, str]:
    """Ownership/sharing is part of the query. Anything the caller can't see is a plain 404."""
    case = db.get(Case, case_id)
    level = None
    if case and case.user_id == user.id:
        level = "owner"
    elif case and user.role == "lawyer":
        share = db.scalar(select(CaseShare).where(CaseShare.case_id == case.id, CaseShare.lawyer_id == user.id, CaseShare.revoked_at.is_(None)))
        if share:
            level = "editor" if share.can_edit else "viewer"
    if not level:
        raise HTTPException(404, "We couldn't find that case.")
    if need == "owner" and level != "owner":
        raise HTTPException(403, "Only the case owner can do this.")
    if need == "edit" and level == "viewer":
        raise HTTPException(403, "You have read-only access to this case.")
    return case, level


def hearing_out(h: Hearing) -> dict:
    return {"id": str(h.id), "hearing_date": h.hearing_date, "purpose": h.purpose, "outcome": h.outcome, "notes": h.notes}


def file_out(f: CaseFile) -> dict:
    return {"id": str(f.id), "name": f.original_name, "size": f.size_bytes, "content_type": f.content_type, "hearing_id": str(f.hearing_id) if f.hearing_id else None, "created_at": f.created_at}


def case_row(c: Case, level: str, owner_name: str | None = None, next_hearing: date | None = None) -> dict:
    return {
        "id": str(c.id), "title": c.title, "court": c.court, "case_no": c.case_no, "case_type": c.case_type, "parties": c.parties,
        "status": c.status, "access": level, "owner": owner_name, "next_hearing": next_hearing, "created_at": c.created_at,
    }


# ------------------------------------------------------------------ cases
class CaseIn(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    court: str = Field(min_length=2, max_length=160)
    case_no: str = Field(min_length=1, max_length=80)
    case_type: Literal["criminal", "civil", "family", "property", "labour", "other"]
    parties: str | None = Field(default=None, max_length=300)


class CasePatch(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    court: str | None = Field(default=None, min_length=2, max_length=160)
    case_no: str | None = Field(default=None, min_length=1, max_length=80)
    parties: str | None = Field(default=None, max_length=300)
    status: Literal["open", "stayed", "decided", "closed"] | None = None


@router.post("", status_code=201)
def create_case(body: CaseIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "citizen":
        raise HTTPException(403, "Only citizens can create cases. Lawyers see cases that clients share with them.")
    if db.scalar(select(func.count()).select_from(Case).where(Case.user_id == user.id)) >= 200:
        raise HTTPException(409, "You have reached the limit of 200 cases.")
    c = Case(user_id=user.id, **body.model_dump())
    db.add(c)
    db.commit()
    return case_row(c, "owner")


@router.get("")
def list_cases(status: str | None = Query(None, max_length=10), user: User = Depends(current_user), db: Session = Depends(get_db)):
    today = datetime.now(PKT).date()
    nxt = select(func.min(Hearing.hearing_date)).where(Hearing.case_id == Case.id, Hearing.hearing_date >= today).correlate(Case).scalar_subquery()
    shared = select(CaseShare.case_id).where(CaseShare.lawyer_id == user.id, CaseShare.revoked_at.is_(None))
    q = select(Case, User.full_name, nxt).join(User, User.id == Case.user_id).where(or_(Case.user_id == user.id, and_(user.role == "lawyer", Case.id.in_(shared))))
    if status in STATUSES:
        q = q.where(Case.status == status)
    rows = db.execute(q.order_by(nxt.asc().nulls_last(), Case.created_at.desc()).limit(200)).all()
    return [case_row(c, "owner" if c.user_id == user.id else "shared", None if c.user_id == user.id else name, n) for c, name, n in rows]


@router.get("/calendar")
def calendar(days: int = Query(90, ge=1, le=365), user: User = Depends(current_user), db: Session = Depends(get_db)):
    today = datetime.now(PKT).date()
    shared = select(CaseShare.case_id).where(CaseShare.lawyer_id == user.id, CaseShare.revoked_at.is_(None))
    rows = db.execute(
        select(Hearing, Case).join(Case, Case.id == Hearing.case_id)
        .where(Hearing.hearing_date >= today, Hearing.hearing_date <= today + timedelta(days=days), or_(Case.user_id == user.id, and_(user.role == "lawyer", Case.id.in_(shared))))
        .order_by(Hearing.hearing_date).limit(300)
    ).all()
    return [{**hearing_out(h), "case_id": str(c.id), "case_title": c.title, "court": c.court} for h, c in rows]


@router.get("/{case_id}")
def get_case(case_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c, level = _access(db, user, case_id)
    hearings = db.scalars(select(Hearing).where(Hearing.case_id == c.id).order_by(Hearing.hearing_date)).all()
    files = db.scalars(select(CaseFile).where(CaseFile.case_id == c.id).order_by(CaseFile.created_at.desc())).all()
    done = [h for h in hearings if h.hearing_date <= datetime.now(PKT).date()]
    owner = db.get(User, c.user_id)
    out = {
        **case_row(c, level, None if level == "owner" else owner.full_name),
        "hearings": [hearing_out(h) for h in hearings], "files": [file_out(f) for f in files],
        "guidance": guide(c.case_type, c.status, len(done), done[-1].outcome if done else None),
    }
    if level == "owner":
        rows = db.execute(select(CaseShare, User).join(User, User.id == CaseShare.lawyer_id).where(CaseShare.case_id == c.id, CaseShare.revoked_at.is_(None))).all()
        out["shares"] = [{"id": str(s.id), "lawyer_id": str(u.id), "name": u.full_name, "can_edit": s.can_edit} for s, u in rows]
    return out


@router.patch("/{case_id}")
def update_case(case_id: uuid.UUID, body: CasePatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c, level = _access(db, user, case_id, "edit")
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    if level != "owner":
        changes = {k: v for k, v in changes.items() if k in ("status",)}  # a lawyer with edit rights may move the status only
    for k, v in changes.items():
        setattr(c, k, v)
    if "status" in changes and level != "owner":
        notify(db, db.get(User, c.user_id), "Case status updated", f"{user.full_name} set “{c.title}” to {c.status}.", f"/app/cases/{c.id}")
    db.commit()
    return case_row(c, level)


@router.delete("/{case_id}", status_code=204)
def delete_case(case_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c, _ = _access(db, user, case_id, "owner")
    stored = db.scalars(select(CaseFile.stored_name).where(CaseFile.case_id == c.id)).all()
    # children first: the schema has no ON DELETE CASCADE on these, which keeps accidental deletes loud
    for model in (CaseFile, CaseShare, Hearing):
        for row in db.scalars(select(model).where(model.case_id == c.id)):
            db.delete(row)
    db.flush()
    db.delete(c)
    audit.record(db, None, user.id, "case.delete", f"case:{c.id}", {})
    db.commit()
    for name in stored:
        (_store_dir() / name).unlink(missing_ok=True)


# ------------------------------------------------------------------ hearings
class HearingIn(BaseModel):
    hearing_date: date
    purpose: str | None = Field(default=None, max_length=300)
    outcome: str | None = Field(default=None, max_length=1000)
    notes: str | None = Field(default=None, max_length=3000)


class HearingPatch(BaseModel):
    hearing_date: date | None = None
    purpose: str | None = Field(default=None, max_length=300)
    outcome: str | None = Field(default=None, max_length=1000)
    notes: str | None = Field(default=None, max_length=3000)


@router.post("/{case_id}/hearings", status_code=201)
def add_hearing(case_id: uuid.UUID, body: HearingIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c, _ = _access(db, user, case_id, "edit")
    if db.scalar(select(func.count()).select_from(Hearing).where(Hearing.case_id == c.id)) >= 300:
        raise HTTPException(409, "This case has reached the limit of 300 hearings.")
    h = Hearing(case_id=c.id, **body.model_dump())
    db.add(h)
    db.commit()
    return hearing_out(h)


def _hearing(db: Session, case_id: uuid.UUID, hid: uuid.UUID) -> Hearing:
    h = db.scalar(select(Hearing).where(Hearing.id == hid, Hearing.case_id == case_id))
    if not h:
        raise HTTPException(404, "We couldn't find that hearing.")
    return h


@router.patch("/{case_id}/hearings/{hid}")
def edit_hearing(case_id: uuid.UUID, hid: uuid.UUID, body: HearingPatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _access(db, user, case_id, "edit")
    h = _hearing(db, case_id, hid)
    changes = body.model_dump(exclude_unset=True)
    if changes.get("hearing_date") is None:
        changes.pop("hearing_date", None)
    elif changes["hearing_date"] != h.hearing_date:
        h.reminded_at = None  # a moved hearing gets a fresh reminder
    for k, v in changes.items():
        setattr(h, k, v)
    db.commit()
    return hearing_out(h)


@router.delete("/{case_id}/hearings/{hid}", status_code=204)
def delete_hearing(case_id: uuid.UUID, hid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _access(db, user, case_id, "edit")
    h = _hearing(db, case_id, hid)
    db.delete(h)  # files attached to it survive: hearing_id is SET NULL
    db.commit()


# ------------------------------------------------------------------ files
@router.post("/{case_id}/files", status_code=201, dependencies=[Depends(rate_limit("case_upload", 60, 3600))])
async def upload_file(case_id: uuid.UUID, file: UploadFile = File(...), hearing_id: uuid.UUID | None = Form(None), user: User = Depends(current_user), db: Session = Depends(get_db)):
    c, _ = _access(db, user, case_id, "edit")
    if db.scalar(select(func.count()).select_from(CaseFile).where(CaseFile.case_id == c.id)) >= MAX_FILES_PER_CASE:
        raise HTTPException(409, f"A case can hold up to {MAX_FILES_PER_CASE} files.")
    if hearing_id:
        _hearing(db, c.id, hearing_id)
    name = os.path.basename((file.filename or "").replace("\\", "/"))[:120] or "file"
    ext = ("." + name.rsplit(".", 1)[-1].lower()) if "." in name else ""
    if ext not in FILE_TYPES:
        raise HTTPException(415, "Upload a PDF, image (PNG or JPG) or Word (.docx) file.")
    limit = get_settings().max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"That file is larger than {get_settings().max_upload_mb} MB.")
    if not data or not data.startswith(FILE_TYPES[ext][0]):
        raise HTTPException(415, "That file doesn't look like a real " + ext[1:].upper() + " file.")
    stored = f"{uuid.uuid4().hex}{ext}"
    (_store_dir() / stored).write_bytes(data)
    f = CaseFile(case_id=c.id, hearing_id=hearing_id, original_name=name, stored_name=stored, content_type=FILE_TYPES[ext][1], size_bytes=len(data))
    db.add(f)
    db.commit()
    return file_out(f)


def _file(db: Session, case_id: uuid.UUID, fid: uuid.UUID) -> CaseFile:
    f = db.scalar(select(CaseFile).where(CaseFile.id == fid, CaseFile.case_id == case_id))
    if not f:
        raise HTTPException(404, "We couldn't find that file.")
    return f


@router.get("/{case_id}/files/{fid}")
def download_file(case_id: uuid.UUID, fid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _access(db, user, case_id)
    f = _file(db, case_id, fid)
    path = _store_dir() / f.stored_name  # stored_name is server-generated hex, never user input
    if not path.is_file():
        raise HTTPException(404, "This file is no longer available.")
    return FileResponse(path, media_type=f.content_type, filename=f.original_name, content_disposition_type="attachment")


@router.delete("/{case_id}/files/{fid}", status_code=204)
def delete_file(case_id: uuid.UUID, fid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _access(db, user, case_id, "edit")
    f = _file(db, case_id, fid)
    stored = f.stored_name
    db.delete(f)
    db.commit()
    (_store_dir() / stored).unlink(missing_ok=True)


# ------------------------------------------------------------------ sharing
class ShareIn(BaseModel):
    lawyer_id: uuid.UUID
    can_edit: bool = False


@router.post("/{case_id}/shares", status_code=201)
def share(case_id: uuid.UUID, body: ShareIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c, _ = _access(db, user, case_id, "owner")
    lawyer = db.scalar(select(User).join(LawyerProfile, LawyerProfile.user_id == User.id).where(User.id == body.lawyer_id, User.is_active, LawyerProfile.status == "approved"))
    if not lawyer:
        raise HTTPException(404, "We couldn't find that lawyer.")
    s = db.scalar(select(CaseShare).where(CaseShare.case_id == c.id, CaseShare.lawyer_id == lawyer.id))
    if s:
        s.can_edit, s.revoked_at = body.can_edit, None
    else:
        s = CaseShare(case_id=c.id, lawyer_id=lawyer.id, can_edit=body.can_edit)
        db.add(s)
    notify(db, lawyer, "A case was shared with you", f"{user.full_name} shared “{c.title}” ({'can update' if body.can_edit else 'read only'}).", f"/app/cases/{c.id}")
    audit.record(db, None, user.id, "case.share", f"case:{c.id}", {"lawyer": str(lawyer.id), "can_edit": body.can_edit})
    db.commit()
    return {"id": str(s.id), "lawyer_id": str(lawyer.id), "name": lawyer.full_name, "can_edit": s.can_edit}


@router.delete("/{case_id}/shares/{share_id}", status_code=204)
def revoke(case_id: uuid.UUID, share_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c, _ = _access(db, user, case_id, "owner")
    s = db.scalar(select(CaseShare).where(CaseShare.id == share_id, CaseShare.case_id == c.id, CaseShare.revoked_at.is_(None)))
    if not s:
        raise HTTPException(404, "We couldn't find that share.")
    s.revoked_at = datetime.now(timezone.utc)
    audit.record(db, None, user.id, "case.unshare", f"case:{c.id}", {"lawyer": str(s.lawyer_id)})
    db.commit()
