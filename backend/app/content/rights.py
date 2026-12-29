"""Load the rights-hub content into the database (idempotent: safe to run repeatedly)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Act, GlossaryTerm, QuizQuestion, RightsGuide, Scenario, Section
from .rights_data import GLOSSARY, GUIDES, QUIZ, SCENARIOS


def resolve(db: Session, ref: str | None):
    """'CrPC 154' -> Section id, or None when that law has not been ingested."""
    if not ref or " " not in ref:
        return None
    act, no = ref.rsplit(" ", 1)
    return db.scalar(select(Section.id).join(Act, Act.id == Section.act_id).where(Act.short_name == act, Section.section_no == no))


def load(db: Session) -> dict:
    n = {"guides": 0, "glossary": 0, "quiz": 0, "scenarios": 0}
    for g in GUIDES:
        row = db.scalar(select(RightsGuide).where(RightsGuide.slug == g["slug"], RightsGuide.language == g["language"]))
        if row:
            row.topic, row.title, row.summary, row.body = g["topic"], g["title"], g["summary"], g["body"]
        else:
            db.add(RightsGuide(**g))
            n["guides"] += 1
    for term, ur, definition, ref in GLOSSARY:
        row = db.scalar(select(GlossaryTerm).where(GlossaryTerm.term == term))
        sid = resolve(db, ref)
        if row:
            row.term_ur, row.definition, row.section_id = ur, definition, sid
        else:
            db.add(GlossaryTerm(term=term, term_ur=ur, definition=definition, section_id=sid))
            n["glossary"] += 1
    for topic, q, opts, correct, why, ref in QUIZ:
        if not db.scalar(select(QuizQuestion.id).where(QuizQuestion.question == q)):
            db.add(QuizQuestion(topic=topic, question=q, options=opts, correct_index=correct, explanation=why, section_id=resolve(db, ref)))
            n["quiz"] += 1
    for s in SCENARIOS:
        if not db.scalar(select(Scenario.id).where(Scenario.title == s["title"])):
            db.add(Scenario(**s))
            n["scenarios"] += 1
    db.commit()
    return n
