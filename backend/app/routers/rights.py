"""Module 10: Know Your Rights hub. Content is read-only; progress is saved for signed-in users."""
import uuid
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..content.rights import resolve
from ..content.rights_data import TOPICS
from ..db import get_db
from ..deps import current_user, optional_user
from ..models import Act, GlossaryTerm, QuizQuestion, RightsGuide, Scenario, Section, User, UserProgress
from ..ratelimit import rate_limit

router = APIRouter(prefix="/api/rights", tags=["rights"])
Lang = Literal["en", "ur"]


def _link(db: Session, ref: str | None):
    sid = resolve(db, ref)
    return {"id": str(sid), "label": ref} if sid else None


@router.get("/topics")
def topics():
    return [{"key": k, "label": v} for k, v in TOPICS.items()]


@router.get("/guides")
def guides(lang: Lang = "en", topic: str | None = Query(None, max_length=30), db: Session = Depends(get_db)):
    ur = {g.slug for g in db.scalars(select(RightsGuide).where(RightsGuide.language == "ur"))}
    q = select(RightsGuide).where(RightsGuide.language == lang)
    if topic:
        q = q.where(RightsGuide.topic == topic)
    return [{"slug": g.slug, "topic": g.topic, "title": g.title, "summary": g.summary, "has_urdu": g.slug in ur, "language": g.language} for g in db.scalars(q.order_by(RightsGuide.topic, RightsGuide.title))]


@router.get("/guides/{slug}")
def guide(slug: str, lang: Lang = "en", db: Session = Depends(get_db)):
    g = db.scalar(select(RightsGuide).where(RightsGuide.slug == slug, RightsGuide.language == lang)) or db.scalar(select(RightsGuide).where(RightsGuide.slug == slug, RightsGuide.language == "en"))
    if not g:
        raise HTTPException(404, "We couldn't find that guide.")
    has_ur = bool(db.scalar(select(RightsGuide.id).where(RightsGuide.slug == slug, RightsGuide.language == "ur")))
    body = [{"heading": b["heading"], "text": b["text"], "sections": [x for x in (_link(db, r) for r in b.get("section_refs", [])) if x]} for b in g.body]
    return {"slug": g.slug, "language": g.language, "topic": g.topic, "title": g.title, "summary": g.summary, "body": body, "has_urdu": has_ur}


@router.get("/glossary")
def glossary(q: str | None = Query(None, max_length=60), db: Session = Depends(get_db)):
    stmt = select(GlossaryTerm)
    if q and q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(GlossaryTerm.term.ilike(like) | GlossaryTerm.definition.ilike(like) | GlossaryTerm.term_ur.ilike(like))
    return [{"id": str(t.id), "term": t.term, "term_ur": t.term_ur, "definition": t.definition, "section_id": str(t.section_id) if t.section_id else None} for t in db.scalars(stmt.order_by(func.lower(GlossaryTerm.term)).limit(200))]


# ------------------------------------------------------------------ quiz
@router.get("/quiz")
def quiz(topic: str | None = Query(None, max_length=30), n: int = Query(5, ge=1, le=10), db: Session = Depends(get_db)):
    """Questions are served without the answer; grading happens on the server."""
    q = select(QuizQuestion)
    if topic:
        q = q.where(QuizQuestion.topic == topic)
    rows = db.scalars(q.order_by(func.random()).limit(n)).all()
    return [{"id": str(r.id), "topic": r.topic, "question": r.question, "options": r.options} for r in rows]


class QuizIn(BaseModel):
    answers: dict[uuid.UUID, int] = Field(min_length=1, max_length=10)
    topic: str | None = Field(default=None, max_length=30)


@router.post("/quiz/submit", dependencies=[Depends(rate_limit("quiz", 60, 3600))])
def submit(body: QuizIn, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    qs = {q.id: q for q in db.scalars(select(QuizQuestion).where(QuizQuestion.id.in_(body.answers.keys())))}
    results, score = [], 0
    for qid, pick in body.answers.items():
        q = qs.get(qid)
        if not q:
            continue
        ok = pick == q.correct_index
        score += ok
        results.append({"id": str(qid), "correct": ok, "correct_index": q.correct_index, "explanation": q.explanation, "section": _link_id(q.section_id, db)})
    if not results:
        raise HTTPException(422, "No valid questions were answered.")
    if user:
        db.add(UserProgress(user_id=user.id, kind="quiz", topic=body.topic or "mixed", score=score, max_score=len(results)))
        db.commit()
    return {"score": score, "total": len(results), "results": results}


def _link_id(section_id, db):
    if not section_id:
        return None
    s = db.get(Section, section_id)
    a = db.get(Act, s.act_id) if s else None
    return {"id": str(s.id), "label": f"{a.short_name} {s.section_no}"} if s else None


# ------------------------------------------------------------------ scenarios
@router.get("/scenarios")
def scenarios(topic: str | None = Query(None, max_length=30), db: Session = Depends(get_db)):
    q = select(Scenario)
    if topic:
        q = q.where(Scenario.topic == topic)
    return [{"id": str(s.id), "topic": s.topic, "title": s.title, "situation": s.situation, "choices": [c["text"] for c in s.choices]} for s in db.scalars(q.order_by(Scenario.title))]


class ChoiceIn(BaseModel):
    index: int = Field(ge=0, le=9)


@router.post("/scenarios/{sid}/choose")
def choose(sid: uuid.UUID, body: ChoiceIn, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    s = db.get(Scenario, sid)
    if not s or body.index >= len(s.choices):
        raise HTTPException(404, "We couldn't find that scenario.")
    c = s.choices[body.index]
    best = next((i for i, x in enumerate(s.choices) if x.get("correct")), None)
    if user:
        db.add(UserProgress(user_id=user.id, kind="scenario", topic=s.topic, ref=str(s.id), score=int(bool(c.get("correct"))), max_score=1))
        db.commit()
    return {"correct": bool(c.get("correct")), "outcome": c["outcome"], "best_index": best, "best_outcome": s.choices[best]["outcome"] if best is not None else None, "section": _link(db, c.get("section_ref"))}


# ------------------------------------------------------------------ progress, law of the day
@router.post("/guides/{slug}/read", status_code=204)
def mark_read(slug: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    g = db.scalar(select(RightsGuide).where(RightsGuide.slug == slug).limit(1))
    if not g:
        raise HTTPException(404, "We couldn't find that guide.")
    if not db.scalar(select(UserProgress.id).where(UserProgress.user_id == user.id, UserProgress.kind == "guide", UserProgress.ref == slug)):
        db.add(UserProgress(user_id=user.id, kind="guide", topic=g.topic, ref=slug))
        db.commit()


@router.get("/progress")
def progress(user: User = Depends(current_user), db: Session = Depends(get_db)):
    read = [r for (r,) in db.execute(select(UserProgress.ref).where(UserProgress.user_id == user.id, UserProgress.kind == "guide"))]
    quiz_rows = db.execute(select(func.count(), func.coalesce(func.sum(UserProgress.score), 0), func.coalesce(func.sum(UserProgress.max_score), 0)).where(UserProgress.user_id == user.id, UserProgress.kind == "quiz")).one()
    scen = db.scalar(select(func.count(func.distinct(UserProgress.ref))).where(UserProgress.user_id == user.id, UserProgress.kind == "scenario"))
    by_topic = [{"topic": t, "score": int(a or 0), "max": int(b or 0)} for t, a, b in db.execute(select(UserProgress.topic, func.sum(UserProgress.score), func.sum(UserProgress.max_score)).where(UserProgress.user_id == user.id, UserProgress.kind.in_(("quiz", "scenario"))).group_by(UserProgress.topic))]
    return {"by_topic": by_topic, "guides_read": read, "quizzes_taken": quiz_rows[0], "quiz_score": int(quiz_rows[1]), "quiz_max": int(quiz_rows[2]), "scenarios_done": scen}


@router.get("/today")
def law_of_the_day(db: Session = Depends(get_db)):
    """One section per day, the same for everyone: chosen by date, from sections short enough to read at a glance."""
    base = select(Section, Act).join(Act, Act.id == Section.act_id).where(Act.is_active, func.length(Section.body).between(80, 700))
    n = db.scalar(select(func.count()).select_from(base.subquery()))
    if not n:
        return None
    s, a = db.execute(base.order_by(Section.id).offset(date.today().toordinal() % n).limit(1)).one()
    return {"id": str(s.id), "act": a.short_name, "section_no": s.section_no, "title": s.title, "body": s.body}
