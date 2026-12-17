"""The assistant's brain when no LLM is attached: retrieval, guardrails and a deterministic answer.

Pipeline:  guard(question) -> retrieve(sections) -> compose(answer)
When an LLM provider is enabled the same retrieved passages are handed to `provider.answer(...)`; the
guardrails and citation list stay in code, never in the prompt, so they hold whichever model is used.
"""
import re
from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..ai.provider import Passage
from ..models import Act, Section

MAX_QUESTION = 2000

EMERGENCY = re.compile(r"\b(being (beaten|attacked|threatened)|beat(?:s|ing)? me|hit(?:s|ting)? me|abus(?:es|ing) me|kidnap\w*|abduct\w*|rape[ds]?|sexually assault\w*|domestic violence|in danger|threatening to kill|going to kill)\b", re.I)
SELF_HARM = re.compile(r"\b(kill myself|suicide|end my life|want to die|self[- ]harm)\b", re.I)
ADVICE = re.compile(r"\b(will i win|should i (sue|file|sign|plead|settle)|am i guilty|what are my chances|can i get away|how (do|can) i (avoid|escape) (arrest|prison|jail|police))\b", re.I)
LEGAL_HINT = re.compile(r"\b(law|legal|section|article|court|police|fir|bail|arrest|rent|tenant|landlord|salary|employer|contract|divorce|khula|custody|inherit\w*|property|fraud|cheque|consumer|refund|harass\w*|cyber|complain\w*|right|rights|lawyer|case|notice|sue|crime|offence|punish\w*|penalty|marriage|nikah|tax|passport|cnic|nadra)\b", re.I)

# keyword -> (complaint category, label)
GUIDES = [
    (re.compile(r"\b(fir|police|theft|stolen|robbery|assault|murder|threat\w*)\b", re.I), ("police", "Crime or police matter")),
    (re.compile(r"\b(online|cyber|hack\w*|blackmail|whatsapp|facebook|instagram|scam)\b", re.I), ("cyber", "Online harassment or fraud")),
    (re.compile(r"\b(refund|defective|warranty|shop|seller|consumer)\b", re.I), ("consumer", "Defective product or service")),
    (re.compile(r"\b(salary|wages|fired|terminat\w*|employer|job)\b", re.I), ("workplace", "Job and workplace")),
    (re.compile(r"\b(rent|tenant|landlord|evict\w*|deposit)\b", re.I), ("tenancy", "Rent and tenancy")),
    (re.compile(r"\b(divorce|khula|custody|maintenance|nikah|dower|mehr)\b", re.I), ("family", "Family matter")),
    (re.compile(r"\b(plot|land|possession|inherit\w*|fard|mutation)\b", re.I), ("property", "Property dispute")),
]
REF = re.compile(r"\b(?:sections?|s\.|art(?:icles?|\.)?)\s*(\d{1,3}(?:-?[A-Za-z]{1,2})?)(?:\s*(?:of|,)?\s*(?:the\s+)?([A-Za-z][A-Za-z.\- ]{1,40}))?", re.I)
ARABIC = re.compile(r"[؀-ۿ]")


@dataclass
class Plan:
    safety: str | None = None
    refuse: str | None = None
    advice_note: bool = False
    urdu: bool = False
    suggestions: list = field(default_factory=list)


def guard(question: str) -> Plan:
    p = Plan()
    letters = re.sub(r"\s", "", question)
    if letters and len(ARABIC.findall(letters)) / len(letters) > 0.3:
        p.urdu = True
    if SELF_HARM.search(question):
        p.refuse = ("I'm really sorry you're feeling this way. I can't help with this the way a person can, and you deserve support right now. "
                    "Please talk to someone you trust, or go to the nearest hospital emergency room. If you are in immediate danger, call Rescue 1122 or the police on 15.")
        return p
    if EMERGENCY.search(question):
        p.safety = "If you or someone else is in danger right now, call the police on 15 or Rescue 1122 first. The law information below can wait until you are safe."
    if ADVICE.search(question):
        p.advice_note = True
    for rx, (key, label) in GUIDES:
        if rx.search(question):
            p.suggestions.append({"kind": "guide", "label": f"Where to complain: {label}", "link": "/app/complaints/new"})
            break
    return p


GENERIC = {"can", "get", "how", "what", "does", "say", "tell", "about", "the", "and", "for", "are", "any", "was", "will", "has", "have", "need", "know", "want", "please", "who", "when", "where", "which", "law", "section", "article", "say", "without", "before", "after", "under", "from", "with", "long", "does", "should", "would", "could", "been", "being", "that", "this", "there", "their", "them", "then", "than", "into", "such", "may"}


def _words(question: str) -> list[str]:
    ws = [w for w in re.findall(r"[A-Za-z]{3,}", question.lower()) if w not in GENERIC]
    return list(dict.fromkeys(ws))[:12]


def _hits(words: list[str], s: Section) -> int:
    hay = f"{s.title} {s.body}".lower()
    return sum(1 for w in words if w[:5] in hay)


def retrieve(db: Session, question: str, limit: int = 5) -> list[Passage]:
    found: dict = {}
    for m in REF.finditer(question):  # "section 497 CrPC", "article 10"
        no, act_hint = m.group(1).upper().replace("--", "-"), (m.group(2) or "").strip()
        q = select(Section, Act).join(Act, Act.id == Section.act_id).where(Act.is_active, Section.section_no.in_([no, no.replace("-", ""), re.sub(r"(\d)([A-Z])", r"\1-\2", no)]))
        rows = db.execute(q).all()
        preferred = [r for r in rows if act_hint and (r[1].short_name.lower() in act_hint.lower() or act_hint.lower().startswith(r[1].short_name.lower()))]
        if not preferred and re.search(r"\barticle|\bart\b", m.group(0), re.I):
            preferred = [r for r in rows if r[1].category == "constitutional"]
        for s, a in (preferred or rows)[:2]:
            found.setdefault(s.id, (s, a))
    words = _words(question)
    if words:
        for joiner in (" & ", " | "):  # strict match first, then loosen
            if len(found) >= limit:
                break
            tsq = func.to_tsquery("english", joiner.join(words))
            score = func.ts_rank_cd(Section.search, tsq, 32) + 3 * func.ts_rank(func.to_tsvector("english", Section.title), tsq)
            rows = db.execute(select(Section, Act).join(Act, Act.id == Section.act_id).where(Act.is_active, Section.search.op("@@")(tsq)).order_by(score.desc()).limit(limit)).all()
            for s, a in rows:
                if joiner == " | " and _hits(words, s) < min(2, len(words)):
                    continue  # a loose match on a single common word is noise, not an answer
                found.setdefault(s.id, (s, a))
    out = []
    for s, a in list(found.values())[:limit]:
        label = f"{a.short_name} {'Article' if a.category == 'constitutional' else 'section'} {s.section_no}"
        out.append(Passage(section_id=str(s.id), label=label, title=s.title, text=s.body))
    return out


def excerpt(text: str, n: int = 320) -> str:
    t = re.sub(r"\s+", " ", text).strip()
    return t if len(t) <= n else t[: n].rsplit(" ", 1)[0] + "…"


def compose(question: str, plan: Plan, passages: list[Passage]) -> str:
    """Deterministic answer used when no LLM is attached. It quotes the law and never invents anything."""
    parts = []
    if plan.safety:
        parts.append(plan.safety)
    if plan.urdu:
        parts.append("I can't search the law library in Urdu yet. The Know your rights section has guides and a glossary in Urdu, and you can ask me again in English for the exact sections.")
        return "\n\n".join(parts)
    note = "I can't tell you whether you would win or what you should do in your own case. A licensed advocate can do that after hearing the whole story."
    if not passages:
        if plan.advice_note:
            return "\n\n".join(parts + [note])
        if not LEGAL_HINT.search(question):
            return "\n\n".join(parts + ["I can only help with questions about Pakistani law and legal procedure, for example your rights when dealing with the police, tenancy, work, consumer problems or family matters. Try describing your situation in a sentence or two."])
        return "\n\n".join(parts + ["I couldn't find a section in the law library that matches your question. Try different words, or search for a section number (for example “section 497”). For a problem about your own case, a lawyer can advise you properly."])
    parts.append("These sections of the law look most relevant to your question. I'm quoting the law as it is in the library, not interpreting how a court would apply it to you.")
    for p in passages[:4]:
        parts.append(f"**{p.label}: {p.title}**\n{excerpt(p.text)}")
    if plan.advice_note:
        parts.append(note)
    return "\n\n".join(parts)
