"""Module 7: judgment library, search, similar cases and research folders."""
import re
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import audit
from ..ai.provider import AINotEnabled, get_provider
from ..config import get_settings
from ..db import get_db
from ..deps import admin_only, current_user
from ..documents.analyzer import UnreadableDocument, extract_text
from ..judgments import link_sections
from ..models import Act, FolderItem, Judgment, JudgmentSection, ResearchFolder, Section, User
from ..ratelimit import rate_limit

router = APIRouter(prefix="/api", tags=["judgments"])
COURTS = ("Supreme Court", "Federal Shariat Court", "Lahore High Court", "Sindh High Court", "Peshawar High Court", "Balochistan High Court", "Islamabad High Court", "Other")


def card(j: Judgment, snippet: str | None = None) -> dict:
    return {"id": str(j.id), "citation": j.citation, "title": j.title, "court": j.court, "year": j.year, "principle": j.principle, "snippet": snippet}


def linked(db: Session, jid: uuid.UUID) -> list[dict]:
    rows = db.execute(select(Section, Act).join(Act, Act.id == Section.act_id).join(JudgmentSection, JudgmentSection.section_id == Section.id).where(JudgmentSection.judgment_id == jid).order_by(Act.short_name, Section.position)).all()
    return [{"id": str(s.id), "label": f"{a.short_name} {s.section_no}", "title": s.title} for s, a in rows]


# ------------------------------------------------------------------ read
@router.get("/judgments", dependencies=[Depends(rate_limit("judg-search", 60, 60))])
def search(
    q: str | None = Query(None, max_length=200), mode: Literal["keyword", "situation"] = "keyword", court: str | None = Query(None, max_length=60), year_from: int | None = Query(None, ge=1900, le=2100),
    year_to: int | None = Query(None, ge=1900, le=2100), section_id: uuid.UUID | None = None, limit: int = Query(20, ge=1, le=50), offset: int = Query(0, ge=0, le=500),
    user: User = Depends(current_user), db: Session = Depends(get_db),
):
    stmt = select(Judgment)
    if court:
        stmt = stmt.where(Judgment.court == court)
    if year_from:
        stmt = stmt.where(Judgment.year >= year_from)
    if year_to:
        stmt = stmt.where(Judgment.year <= year_to)
    if section_id:
        stmt = stmt.where(Judgment.id.in_(select(JudgmentSection.judgment_id).where(JudgmentSection.section_id == section_id)))
    if q and q.strip():
        term = q.strip()
        if mode == "situation":  # similar-case search: describe the facts in plain words; any strong word can match, ranking decides
            words = list(dict.fromkeys(w for w in re.findall(r"[A-Za-z]{4,}", term.lower())))[:15]
            tsq = func.to_tsquery("english", " | ".join(words)) if words else func.plainto_tsquery("english", term)
        else:
            tsq = func.websearch_to_tsquery("english", term)
        rank = func.ts_rank_cd(Judgment.search, tsq, 32).label("rank")
        hl = func.ts_headline("english", Judgment.body, tsq, "MaxWords=35, MinWords=15, StartSel=<mark>, StopSel=</mark>, MaxFragments=1").label("hl")
        like = f"%{term}%"
        text_hit = Judgment.search.op("@@", is_comparison=True)(tsq)
        meta_hit = (Judgment.citation.ilike(like) | Judgment.bench.ilike(like) | Judgment.title.ilike(like)) if mode == "keyword" else text_hit
        rows = db.execute(stmt.where(text_hit | meta_hit).with_only_columns(Judgment, rank, hl).order_by((Judgment.citation.ilike(like)).desc(), rank.desc()).limit(limit).offset(offset)).all()
        items = [card(j, h if rk else None) for j, rk, h in rows]
    else:
        items = [card(j) for j in db.scalars(stmt.order_by(Judgment.year.desc(), Judgment.title).limit(limit).offset(offset))]
    total = db.scalar(select(func.count()).select_from(Judgment))
    return {"total": total, "results": items}


@router.get("/judgments/filters")
def filters(user: User = Depends(current_user), db: Session = Depends(get_db)):
    courts = [c for (c,) in db.execute(select(Judgment.court).distinct().order_by(Judgment.court))]
    lo, hi = db.execute(select(func.min(Judgment.year), func.max(Judgment.year))).one()
    return {"courts": courts, "year_min": lo, "year_max": hi}


def _ai_summary(j: Judgment) -> str | None:
    """Return an AI-generated summary of a judgment body, or None if AI is off or the call fails."""
    try:
        result = get_provider().summarise_judgment(j.body)
        return result.get("summary")
    except AINotEnabled:
        return None


@router.get("/judgments/{jid}")
def get_one(jid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    j = db.get(Judgment, jid)
    if not j:
        raise HTTPException(404, "We couldn't find that judgment.")
    secs = linked(db, j.id)
    similar = []
    if secs:  # similar = shares the most cited sections; ties broken by year
        shared = func.count(JudgmentSection.section_id).label("shared")
        ids = [uuid.UUID(s["id"]) for s in secs]
        rows = db.execute(select(Judgment, shared).join(JudgmentSection, JudgmentSection.judgment_id == Judgment.id).where(JudgmentSection.section_id.in_(ids), Judgment.id != j.id).group_by(Judgment.id).order_by(shared.desc(), Judgment.year.desc()).limit(5)).all()
        similar = [{**card(x), "shared_sections": n} for x, n in rows]
    ai_summary = _ai_summary(j)
    return {**card(j), "bench": j.bench, "facts": j.facts, "issue": j.issue, "decision": j.decision, "body": j.body, "sections": secs, "similar": similar, "ai_summary": ai_summary}


@router.get("/laws/sections/{section_id}/judgments")
def for_section(section_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Judgment).join(JudgmentSection, JudgmentSection.judgment_id == Judgment.id).where(JudgmentSection.section_id == section_id).order_by(Judgment.year.desc()).limit(20)).all()
    return [card(j) for j in rows]


# ------------------------------------------------------------------ admin write
class JudgmentIn(BaseModel):
    citation: str = Field(min_length=3, max_length=80)
    title: str = Field(min_length=3, max_length=250)
    court: str = Field(min_length=2, max_length=80)
    year: int = Field(ge=1900, le=2100)
    bench: str | None = Field(default=None, max_length=300)
    facts: str | None = Field(default=None, max_length=5000)
    issue: str | None = Field(default=None, max_length=3000)
    decision: str | None = Field(default=None, max_length=3000)
    principle: str | None = Field(default=None, max_length=1500)
    body: str = Field(min_length=50, max_length=400_000)
    section_ids: list[uuid.UUID] | None = Field(default=None, max_length=60, description="Omit to link sections automatically from the text")


def _save(db: Session, j: Judgment, body: JudgmentIn):
    for k, v in body.model_dump(exclude={"section_ids"}).items():
        setattr(j, k, v)
    db.add(j)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A judgment with that citation already exists.")
    ids = body.section_ids if body.section_ids is not None else link_sections(db, " ".join(filter(None, [body.title, body.principle, body.body])))
    db.query(JudgmentSection).filter(JudgmentSection.judgment_id == j.id).delete()
    for sid in dict.fromkeys(ids):
        if db.get(Section, sid):
            db.add(JudgmentSection(judgment_id=j.id, section_id=sid))


@router.post("/admin/judgments/extract", dependencies=[Depends(rate_limit("judg-extract", 20, 3600))])
async def extract(file: UploadFile = File(...), admin: User = Depends(admin_only)):
    limit = get_settings().max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "That file is too large.")
    try:
        return {"body": extract_text(file.filename or "", data)}
    except UnreadableDocument as e:
        raise HTTPException(422, str(e))


@router.post("/admin/judgments", status_code=201)
def create(body: JudgmentIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    j = Judgment()
    _save(db, j, body)
    audit.record(db, None, admin.id, "judgment.create", f"judgment:{j.id}", {"citation": j.citation})
    db.commit()
    return card(j)


@router.put("/admin/judgments/{jid}")
def update(jid: uuid.UUID, body: JudgmentIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    j = db.get(Judgment, jid)
    if not j:
        raise HTTPException(404, "We couldn't find that judgment.")
    _save(db, j, body)
    audit.record(db, None, admin.id, "judgment.update", f"judgment:{j.id}", {})
    db.commit()
    return card(j)


@router.delete("/admin/judgments/{jid}", status_code=204)
def remove(jid: uuid.UUID, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    j = db.get(Judgment, jid)
    if not j:
        raise HTTPException(404, "We couldn't find that judgment.")
    db.query(FolderItem).filter(FolderItem.judgment_id == j.id).delete()
    db.delete(j)
    audit.record(db, None, admin.id, "judgment.delete", f"judgment:{jid}", {})
    db.commit()


# ------------------------------------------------------------------ research folders
class FolderIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class ItemIn(BaseModel):
    judgment_id: uuid.UUID
    note: str | None = Field(default=None, max_length=3000)
    highlight: str | None = Field(default=None, max_length=1500)


class ItemPatch(BaseModel):
    note: str | None = Field(default=None, max_length=3000)
    highlight: str | None = Field(default=None, max_length=1500)


def _folder(db: Session, user: User, fid: uuid.UUID) -> ResearchFolder:
    f = db.scalar(select(ResearchFolder).where(ResearchFolder.id == fid, ResearchFolder.user_id == user.id))
    if not f:
        raise HTTPException(404, "We couldn't find that folder.")
    return f


@router.get("/folders")
def folders(user: User = Depends(current_user), db: Session = Depends(get_db)):
    n = func.count(FolderItem.id)
    rows = db.execute(select(ResearchFolder, n).join(FolderItem, FolderItem.folder_id == ResearchFolder.id, isouter=True).where(ResearchFolder.user_id == user.id).group_by(ResearchFolder.id).order_by(ResearchFolder.name)).all()
    return [{"id": str(f.id), "name": f.name, "count": c} for f, c in rows]


@router.post("/folders", status_code=201)
def new_folder(body: FolderIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if db.scalar(select(func.count()).select_from(ResearchFolder).where(ResearchFolder.user_id == user.id)) >= 50:
        raise HTTPException(409, "You can have up to 50 folders.")
    f = ResearchFolder(user_id=user.id, name=body.name.strip())
    db.add(f)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "You already have a folder with that name.")
    return {"id": str(f.id), "name": f.name, "count": 0}


@router.get("/folders/{fid}")
def folder(fid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    f = _folder(db, user, fid)
    rows = db.execute(select(FolderItem, Judgment).join(Judgment, Judgment.id == FolderItem.judgment_id).where(FolderItem.folder_id == f.id).order_by(FolderItem.created_at.desc())).all()
    return {"id": str(f.id), "name": f.name, "items": [{"id": str(i.id), "note": i.note, "highlight": i.highlight, "judgment": card(j)} for i, j in rows]}


@router.delete("/folders/{fid}", status_code=204)
def delete_folder(fid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    f = _folder(db, user, fid)
    db.query(FolderItem).filter(FolderItem.folder_id == f.id).delete()
    db.delete(f)
    db.commit()


@router.post("/folders/{fid}/items", status_code=201)
def add_item(fid: uuid.UUID, body: ItemIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    f = _folder(db, user, fid)
    if not db.get(Judgment, body.judgment_id):
        raise HTTPException(404, "We couldn't find that judgment.")
    i = FolderItem(folder_id=f.id, judgment_id=body.judgment_id, note=body.note, highlight=body.highlight)
    db.add(i)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That judgment is already in this folder.")
    return {"id": str(i.id)}


def _item(db: Session, user: User, fid: uuid.UUID, iid: uuid.UUID) -> FolderItem:
    f = _folder(db, user, fid)
    i = db.scalar(select(FolderItem).where(FolderItem.id == iid, FolderItem.folder_id == f.id))
    if not i:
        raise HTTPException(404, "We couldn't find that item.")
    return i


@router.patch("/folders/{fid}/items/{iid}")
def edit_item(fid: uuid.UUID, iid: uuid.UUID, body: ItemPatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    i = _item(db, user, fid, iid)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(i, k, v)
    db.commit()
    return {"id": str(i.id), "note": i.note, "highlight": i.highlight}


@router.delete("/folders/{fid}/items/{iid}", status_code=204)
def remove_item(fid: uuid.UUID, iid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(_item(db, user, fid, iid))
    db.commit()
