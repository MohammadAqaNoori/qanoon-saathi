"""Module 3: legal knowledge base, search, browsing and bookmarks."""
import re
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..ai.provider import AINotEnabled, Passage, get_provider
from ..db import get_db
from ..deps import current_user, optional_user
from ..models import LAW_CATEGORIES, Act, Bookmark, Section, User
from ..ratelimit import rate_limit

router = APIRouter(prefix="/api/laws", tags=["laws"])
CATEGORIES = set(re.findall(r"'(\w+)'", LAW_CATEGORIES))
Category = Literal["constitutional", "criminal", "civil", "family", "property", "labour", "cyber", "consumer", "commercial", "evidence", "tax", "corporate", "immigration", "intellectual"]

# "489-F", "section 497", "s. 154", "art 25", "article 10A"
SECTION_REF = re.compile(r"^\s*(?:sec(?:tion)?\.?|s\.?|art(?:icle)?\.?|rule)?\s*(\d{1,3})\s*-?\s*([A-Za-z]{1,2})?\s*$", re.I)


def act_out(a: Act, count: int | None = None) -> dict:
    return {"id": str(a.id), "short_name": a.short_name, "title": a.title, "year": a.year, "category": a.category, "description": a.description, **({"section_count": count} if count is not None else {})}


def section_card(s: Section, a: Act, snippet: str | None = None) -> dict:
    return {
        "id": str(s.id),
        "act_id": str(a.id),
        "act": a.short_name,
        "act_title": a.title,
        "category": a.category,
        "section_no": s.section_no,
        "title": s.title,
        "snippet": snippet if snippet is not None else s.body[:220],
    }


@router.get("/acts")
def list_acts(category: Category | None = None, db: Session = Depends(get_db)):
    q = select(Act, func.count(Section.id)).join(Section, Section.act_id == Act.id, isouter=True).where(Act.is_active)
    if category:
        q = q.where(Act.category == category)
    rows = db.execute(q.group_by(Act.id).order_by(Act.category, Act.year)).all()
    return [act_out(a, n) for a, n in rows]


@router.get("/acts/{act_id}")
def get_act(act_id: uuid.UUID, db: Session = Depends(get_db)):
    act = db.get(Act, act_id)
    if not act or not act.is_active:
        raise HTTPException(404, "We couldn't find that law.")
    rows = db.execute(
        select(Section.id, Section.section_no, Section.title, Section.chapter).where(Section.act_id == act_id).order_by(Section.position)
    ).all()
    chapters: list[dict] = []
    for sid, no, title, chapter in rows:
        if not chapters or chapters[-1]["name"] != chapter:
            chapters.append({"name": chapter, "sections": []})
        chapters[-1]["sections"].append({"id": str(sid), "section_no": no, "title": title})
    return {**act_out(act, len(rows)), "chapters": chapters}


def _bookmark_of(db: Session, user: User | None, section_id: uuid.UUID):
    if not user:
        return None
    return db.scalar(select(Bookmark).where(Bookmark.user_id == user.id, Bookmark.section_id == section_id))


@router.get("/sections/{section_id}")
def get_section(section_id: uuid.UUID, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    sec = db.get(Section, section_id)
    if not sec:
        raise HTTPException(404, "We couldn't find that section.")
    act = db.get(Act, sec.act_id)
    prev_ = db.execute(select(Section.id, Section.section_no, Section.title).where(Section.act_id == act.id, Section.position < sec.position).order_by(Section.position.desc()).limit(1)).first()
    next_ = db.execute(select(Section.id, Section.section_no, Section.title).where(Section.act_id == act.id, Section.position > sec.position).order_by(Section.position).limit(1)).first()
    bm = _bookmark_of(db, user, sec.id)
    nav = lambda r: {"id": str(r[0]), "section_no": r[1], "title": r[2]} if r else None  # noqa: E731
    return {
        **section_card(sec, act, snippet=""),
        "chapter": sec.chapter,
        "body": sec.body,
        "previous": nav(prev_),
        "next": nav(next_),
        "bookmark": {"id": str(bm.id), "note": bm.note} if bm else None,
    }


@router.get("/sections/{section_id}/explain", dependencies=[Depends(rate_limit("law-explain", 20, 3600))])
def explain_section(
    section_id: uuid.UUID,
    language: str = Query(default="en", pattern="^(en|ur)$"),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Return a plain-language explanation of a section. AI explanation when enabled, rule-based excerpt otherwise."""
    sec = db.get(Section, section_id)
    if not sec:
        raise HTTPException(404, "We couldn't find that section.")
    act = db.get(Act, sec.act_id)
    label = f"{act.short_name} {'Article' if act.category == 'constitutional' else 'section'} {sec.section_no}"
    passage = Passage(section_id=str(sec.id), label=label, title=sec.title, text=sec.body)
    try:
        explanation = get_provider().explain_section(passage, language)
        return {"explanation": explanation, "ai": True}
    except AINotEnabled:
        # Fallback: return the first 500 characters of the section body as a readable excerpt
        body = re.sub(r"\s+", " ", sec.body).strip()
        excerpt = body[:500] + ("…" if len(body) > 500 else "")
        return {"explanation": excerpt, "ai": False}


@router.get("/search", dependencies=[Depends(rate_limit("law-search", 60, 60))])
def search(
    q: str = Query(min_length=1, max_length=200),
    category: Category | None = None,
    act: str | None = Query(default=None, max_length=60),
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0, le=500),
    db: Session = Depends(get_db),
):
    """Hybrid search: exact section/article numbers first, then ranked full-text, then fuzzy title matches."""
    q = q.strip()
    filters = []
    if category:
        filters.append(Act.category == category)
    if act:
        filters.append(func.lower(Act.short_name) == act.lower())
    results: dict[uuid.UUID, dict] = {}

    m = SECTION_REF.match(q)
    if m:
        no = f"{int(m.group(1))}{('-' + m.group(2).upper()) if m.group(2) else ''}"
        for s, a in db.execute(select(Section, Act).join(Act).where(Section.section_no == no, Act.is_active, *filters).order_by(Act.year)).all():
            results[s.id] = {**section_card(s, a), "match": "exact"}

    tsq = func.websearch_to_tsquery("english", q)
    rank = func.ts_rank_cd(Section.search, tsq, 32).label("rank")
    headline = func.ts_headline("english", Section.body, tsq, "MaxWords=35, MinWords=18, StartSel=<mark>, StopSel=</mark>, MaxFragments=1").label("hl")
    fts = db.execute(
        select(Section, Act, rank, headline).join(Act).where(Section.search.op("@@")(tsq), Act.is_active, *filters).order_by(rank.desc()).limit(limit).offset(offset)
    ).all()
    for s, a, _, hl in fts:
        results.setdefault(s.id, {**section_card(s, a, snippet=hl), "match": "text"})

    if len(results) < limit and len(q) >= 4:
        sim = func.similarity(Section.title, q).label("sim")
        for s, a, _ in db.execute(select(Section, Act, sim).join(Act).where(sim > 0.25, Act.is_active, *filters).order_by(sim.desc()).limit(10)).all():
            results.setdefault(s.id, {**section_card(s, a), "match": "similar"})

    items = list(results.values())[: limit + (3 if m else 0)]
    return {"query": q, "count": len(items), "results": items}


# ------------------------------------------------------------------ bookmarks
class BookmarkIn(BaseModel):
    section_id: uuid.UUID
    note: str | None = Field(default=None, max_length=2000)


class NoteIn(BaseModel):
    note: str | None = Field(default=None, max_length=2000)


def _bm_out(b: Bookmark, s: Section, a: Act) -> dict:
    return {"id": str(b.id), "note": b.note, "created_at": b.created_at, "section": section_card(s, a)}


@router.get("/bookmarks")
def list_bookmarks(category: Category | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = select(Bookmark, Section, Act).join(Section, Bookmark.section_id == Section.id).join(Act, Section.act_id == Act.id).where(Bookmark.user_id == user.id)
    if category:
        q = q.where(Act.category == category)
    return [_bm_out(b, s, a) for b, s, a in db.execute(q.order_by(Bookmark.created_at.desc()).limit(200)).all()]


@router.post("/bookmarks", status_code=201)
def add_bookmark(body: BookmarkIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    sec = db.get(Section, body.section_id)
    if not sec:
        raise HTTPException(404, "We couldn't find that section.")
    existing = _bookmark_of(db, user, sec.id)
    if existing:
        return _bm_out(existing, sec, db.get(Act, sec.act_id))
    bm = Bookmark(user_id=user.id, section_id=sec.id, note=body.note)
    db.add(bm)
    try:
        db.commit()
    except IntegrityError:  # double-click race: the unique constraint decides
        db.rollback()
        bm = _bookmark_of(db, user, sec.id)
    return _bm_out(bm, sec, db.get(Act, sec.act_id))


@router.patch("/bookmarks/{bookmark_id}")
def update_note(bookmark_id: uuid.UUID, body: NoteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    # Ownership is part of the lookup: someone else's bookmark is simply "not found".
    bm = db.scalar(select(Bookmark).where(Bookmark.id == bookmark_id, Bookmark.user_id == user.id))
    if not bm:
        raise HTTPException(404, "We couldn't find that bookmark.")
    bm.note = body.note
    db.commit()
    sec = db.get(Section, bm.section_id)
    return _bm_out(bm, sec, db.get(Act, sec.act_id))


@router.delete("/bookmarks/{bookmark_id}", status_code=204)
def remove_bookmark(bookmark_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    bm = db.scalar(select(Bookmark).where(Bookmark.id == bookmark_id, Bookmark.user_id == user.id))
    if not bm:
        raise HTTPException(404, "We couldn't find that bookmark.")
    db.delete(bm)
    db.commit()
