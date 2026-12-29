"""Judgment helpers: link a judgment's text to the statute sections it cites."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Act, Section

# "section 302 PPC", "sections 302 and 34 of the Pakistan Penal Code", "s. 497 CrPC", "Article 199 of the Constitution"
CITE = re.compile(r"\b(?:sections?|s\.|ss\.|articles?)\s+(?P<nums>\d+[A-Za-z]?(?:\s*(?:,|and|&|/)\s*\d+[A-Za-z]?)*)\s*(?:\(\d+\)\s*)?(?:of\s+(?:the\s+)?)?(?=(?P<act>[A-Za-z][\w.()' -]{1,80}))", re.I)


def link_sections(db: Session, text: str, cap: int = 40) -> list:
    """Return Section ids cited in the text. Matches against short names ("PPC") and full titles."""
    acts = db.execute(select(Act.id, Act.short_name, Act.title).where(Act.is_active)).all()
    names = {}
    for aid, short, title in acts:
        names[short.lower()] = aid
        names[re.sub(r",?\s*\d{4}$", "", title.lower().removeprefix("the ")).strip()] = aid
    names = dict(sorted(names.items(), key=lambda kv: -len(kv[0])))  # longest name first
    found: dict = {}
    for m in CITE.finditer(text[:400_000]):
        phrase = m.group("act").strip().lower().removeprefix("the ")
        aid = next((a for n, a in names.items() if phrase == n or phrase.startswith(n + " ") or phrase.startswith(n + ",")), None)
        if not aid:
            continue
        for no in re.findall(r"\d+[A-Za-z]?", m.group("nums")):
            sid = db.scalar(select(Section.id).where(Section.act_id == aid, Section.section_no.ilike(no)))
            if sid:
                found[sid] = True
        if len(found) >= cap:
            break
    return list(found)
