"""The assistant's brain: retrieval, guardrails and answer composition.

Pipeline:  guard(question) -> retrieve(sections) -> compose(answer)
When an LLM provider is enabled the same retrieved passages are handed to `provider.answer(...)`;
guardrails and citation list stay in code, so they hold whichever model is used.
"""
import re
from dataclasses import dataclass, field

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..ai.provider import Passage
from ..models import Act, Section

MAX_QUESTION = 2000

EMERGENCY = re.compile(
    r"\b(being (beaten|attacked|threatened)|beat(?:s|ing)? me|hit(?:s|ting)? me"
    r"|abus(?:es|ing) me|kidnap\w*|abduct\w*|rape[ds]?|sexually assault\w*"
    r"|domestic violence|in danger|threatening to kill|going to kill)\b", re.I)
SELF_HARM = re.compile(
    r"\b(kill myself|suicide|end my life|want to die|self[- ]harm)\b", re.I)
ADVICE = re.compile(
    r"\b(will i win|should i (sue|file|sign|plead|settle)|am i guilty"
    r"|what are my chances|can i get away"
    r"|how (do|can) i (avoid|escape) (arrest|prison|jail|police))\b", re.I)
LEGAL_HINT = re.compile(
    r"\b(law|legal|section|article|court|police|fir|bail|arrest|rent|tenant|landlord"
    r"|salary|employer|contract|divorce|khula|custody|inherit\w*|property|fraud|cheque"
    r"|consumer|refund|harass\w*|cyber|complain\w*|right|rights|lawyer|case|notice|sue"
    r"|crime|offence|punish\w*|penalty|marriage|nikah|tax|passport|cnic|nadra"
    r"|murder|theft|assault|evidence|witness|deed|registration|stamp|trademark"
    r"|company|partner|labour|worker|wage|dismiss|terminat\w*|gratuity|eobi)\b", re.I)

# Urdu character range
ARABIC = re.compile(r"[؀-ۿ]")

# keyword patterns -> complaint guide suggestion
COMPLAINT_GUIDES = [
    (re.compile(r"\b(fir|police|theft|stolen|robbery|assault|murder|threat\w*|arrest)\b", re.I),
     ("police", "Crime or police matter")),
    (re.compile(r"\b(online|cyber|hack\w*|blackmail|whatsapp|facebook|instagram|scam|peca)\b", re.I),
     ("cyber", "Online harassment or fraud")),
    (re.compile(r"\b(refund|defective|warranty|shop|seller|consumer|product)\b", re.I),
     ("consumer", "Defective product or service")),
    (re.compile(r"\b(salary|wages|fired|terminat\w*|employer|job|dismiss)\b", re.I),
     ("workplace", "Job and workplace")),
    (re.compile(r"\b(rent|tenant|landlord|evict\w*|deposit)\b", re.I),
     ("tenancy", "Rent and tenancy")),
    (re.compile(r"\b(divorce|khula|custody|maintenance|nikah|dower|mehr|talaq)\b", re.I),
     ("family", "Family matter")),
    (re.compile(r"\b(plot|land|possess\w*|inherit\w*|fard|mutation|property)\b", re.I),
     ("property", "Property dispute")),
    (re.compile(r"\b(tax|income tax|sales tax|return|assessment|fbr)\b", re.I),
     ("tax", "Tax matter")),
]

# Exact section references: "section 497", "s. 154", "article 10A", "art. 25"
REF = re.compile(
    r"\b(?:sections?|s\.|ss\.|art(?:icles?|\.)?)\s*"
    r"(\d{1,3}(?:-?[A-Za-z]{1,2})?)(?:\s*(?:of|,)?\s*(?:the\s+)?"
    r"([A-Za-z][A-Za-z.\- ]{1,40}))?",
    re.I,
)

# Stop words for FTS
GENERIC = {
    "can", "get", "how", "what", "does", "say", "tell", "about", "the", "and",
    "for", "are", "any", "was", "will", "has", "have", "need", "know", "want",
    "please", "who", "when", "where", "which", "law", "section", "article",
    "say", "without", "before", "after", "under", "from", "with", "long",
    "should", "would", "could", "been", "being", "that", "this", "there",
    "their", "them", "then", "than", "into", "such", "may", "also", "just",
    "not", "but", "its", "our", "your", "my", "do",
}

# Everyday words -> legal vocabulary (first 5 chars of key matched)
SYNONYMS = {
    "landl": ["ejectment", "tenancy", "premises", "possession"],
    "tenan": ["ejectment", "tenancy", "premises", "lease"],
    "evict": ["ejectment", "tenancy", "premises"],
    "rent":  ["tenancy", "premises", "lease", "rent"],
    "fired": ["dismissal", "termination", "employment", "workman"],
    "dismi": ["dismissal", "termination", "employment"],
    "termi": ["termination", "dismissal", "notice"],
    "salar": ["wages", "payment", "employment"],
    "wages": ["wages", "payment", "employer"],
    "boss":  ["employer", "employment"],
    "emplo": ["employer", "employment", "workman"],
    "chequ": ["cheque", "dishonour", "dishonestly"],
    "bounc": ["cheque", "dishonour"],
    "divor": ["dissolution", "talaq", "marriage", "khula"],
    "khula": ["dissolution", "marriage", "khula"],
    "husba": ["marriage", "wife", "maintenance"],
    "maint": ["maintenance", "wife", "family"],
    "custo": ["guardian", "custody", "minor", "guardianship"],
    "harra": ["harassment", "cyber", "electronic", "stalking"],
    "black": ["blackmail", "electronic", "cyber", "intimidate"],
    "onlin": ["electronic", "cyber", "internet"],
    "cheat": ["cheating", "fraud", "dishonestly", "deceive"],
    "scam":  ["cheating", "fraud", "dishonestly"],
    "fraud": ["cheating", "fraud", "dishonestly"],
    "arres": ["arrest", "custody", "warrant", "remand"],
    "jail":  ["imprisonment", "custody", "bail"],
    "stole": ["theft", "dishonestly", "robbery"],
    "theft": ["theft", "dishonestly", "robbery"],
    "beat":  ["hurt", "assault", "force"],
    "hit":   ["hurt", "assault", "force"],
    "attac": ["assault", "hurt", "force"],
    "murde": ["murder", "qatl", "culpable"],
    "inher": ["succession", "inheritance", "heir", "estate"],
    "bribe": ["gratification", "corruption", "public servant"],
    "refun": ["consumer", "defective", "goods", "refund"],
    "defec": ["consumer", "defective", "goods"],
    "tax":   ["income", "tax", "assessment", "return"],
    "compa": ["company", "director", "shareholder"],
    "loan":  ["debt", "repayment", "contract"],
    "contr": ["contract", "agreement", "breach"],
    "plot":  ["immovable", "possession", "transfer", "property"],
    "land":  ["immovable", "possession", "transfer", "property"],
    "threa": ["criminal intimidation", "threat", "intimidation"],
    "trade": ["trademark", "mark", "registration", "goods"],
    "copyr": ["copyright", "author", "work", "publication"],
    "gratuity": ["gratuity", "service", "employee", "termination"],
    "worke": ["workman", "employee", "employer", "wages"],
    "labou": ["workman", "employment", "wages", "factory"],
    "busin": ["company", "partnership", "contract", "trade"],
    "partn": ["partnership", "firm", "partner", "agreement"],
    "deed":  ["transfer", "registration", "stamp", "property"],
    "mutan": ["mutation", "revenue", "land", "transfer"],
    "inher": ["succession", "heir", "inheritance", "estate"],
    "stamp": ["stamp", "duty", "instrument", "registration"],
    "regis": ["registration", "document", "deed", "transfer"],
}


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
        p.refuse = (
            "I'm really sorry you're feeling this way. I can't help with this the way "
            "a person can, and you deserve support right now. Please talk to someone "
            "you trust, or go to the nearest hospital emergency room. If you are in "
            "immediate danger, call Rescue 1122 or the police on 15."
        )
        return p
    if EMERGENCY.search(question):
        p.safety = (
            "If you or someone else is in danger right now, call the police on 15 or "
            "Rescue 1122 first. The law information below can wait until you are safe."
        )
    if ADVICE.search(question):
        p.advice_note = True
    for rx, (key, label) in COMPLAINT_GUIDES:
        if rx.search(question):
            p.suggestions.append({
                "kind": "guide",
                "label": f"Where to complain: {label}",
                "link": "/app/complaints/new",
            })
            break
    return p


def expand(words: list[str]) -> list[str]:
    """Add legal vocabulary for everyday words. Original words come first."""
    extra = [t for w in words for t in SYNONYMS.get(w[:5], [])]
    return list(dict.fromkeys(words + [t for t in extra if t not in words]))[:20]


def _words(question: str) -> list[str]:
    ws = [w for w in re.findall(r"[A-Za-z]{3,}", question.lower()) if w not in GENERIC]
    return list(dict.fromkeys(ws))[:12]


def _hits(words: list[str], s: Section) -> int:
    hay = f"{s.title} {s.body}".lower()
    return sum(1 for w in words if w[:5] in hay)


def _safe_tsquery(terms: list[str], joiner: str) -> str | None:
    """Build a tsquery string, skipping terms that would cause syntax errors."""
    clean = [re.sub(r"[^\w]", "", t) for t in terms if re.sub(r"[^\w]", "", t)]
    if not clean:
        return None
    return joiner.join(t.replace(" ", " <-> ") for t in clean)


def retrieve(db: Session, question: str, limit: int = 5) -> list[Passage]:
    found: dict = {}

    # Pass 1: exact section references ("section 497 CrPC", "article 10")
    for m in REF.finditer(question):
        no = m.group(1).upper().replace("--", "-")
        act_hint = (m.group(2) or "").strip()
        variants = [no, no.replace("-", ""), re.sub(r"(\d)([A-Z])", r"\1-\2", no)]
        q = (
            select(Section, Act)
            .join(Act, Act.id == Section.act_id)
            .where(Act.is_active, Section.section_no.in_(variants))
        )
        rows = db.execute(q).all()
        preferred = [
            r for r in rows
            if act_hint and (
                r[1].short_name.lower() in act_hint.lower()
                or act_hint.lower().startswith(r[1].short_name.lower()[:4])
            )
        ]
        if not preferred and re.search(r"\barticle|\bart\b", m.group(0), re.I):
            preferred = [r for r in rows if r[1].category == "constitutional"]
        for s, a in (preferred or rows)[:2]:
            found.setdefault(s.id, (s, a))

    # Pass 2: full-text search (strict AND first, then loose OR with synonyms)
    words = _words(question)
    if words:
        loose = expand(words)
        for pass_words, joiner in [(words, " & "), (loose, " | ")]:
            if len(found) >= limit:
                break
            ts_str = _safe_tsquery(pass_words, joiner)
            if not ts_str:
                continue
            try:
                tsq = func.to_tsquery("english", ts_str)
                score = (
                    func.ts_rank_cd(Section.search, tsq, 32)
                    + 3 * func.ts_rank(func.to_tsvector("english", Section.title), tsq)
                )
                rows = db.execute(
                    select(Section, Act)
                    .join(Act, Act.id == Section.act_id)
                    .where(Act.is_active, Section.search.op("@@")(tsq))
                    .order_by(score.desc())
                    .limit(limit)
                ).all()
                for s, a in rows:
                    if joiner == " | " and _hits(loose, s) < min(2, len(words)):
                        continue  # single weak word match is noise
                    found.setdefault(s.id, (s, a))
            except Exception:
                continue  # malformed query — skip silently

    # Pass 3: trigram fallback if still empty (handles typos / short queries)
    if not found and words:
        term = " ".join(words[:4])
        try:
            sim = func.similarity(Section.title, term).label("sim")
            rows = db.execute(
                select(Section, Act, sim)
                .join(Act, Act.id == Section.act_id)
                .where(sim > 0.2, Act.is_active)
                .order_by(sim.desc())
                .limit(3)
            ).all()
            for s, a, _ in rows:
                found.setdefault(s.id, (s, a))
        except Exception:
            pass

    out = []
    for s, a in list(found.values())[:limit]:
        label = (
            f"{a.short_name} Article {s.section_no}"
            if a.category == "constitutional"
            else f"{a.short_name} section {s.section_no}"
        )
        out.append(Passage(section_id=str(s.id), label=label, title=s.title, text=s.body))
    return out


def excerpt(text: str, n: int = 400) -> str:
    t = re.sub(r"\s+", " ", text).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def compose(question: str, plan: Plan, passages: list[Passage]) -> str:
    """Deterministic answer used when no LLM is attached. Quotes the law, never invents."""
    parts = []
    if plan.safety:
        parts.append(plan.safety)

    if plan.urdu:
        parts.append(
            "آپ نے اردو میں سوال کیا ہے۔ ابھی قانون لائبریری میں اردو میں تلاش ممکن نہیں، "
            "لیکن 'اپنے حقوق جانیں' سیکشن میں اردو رہنمائی اور لغت موجود ہے۔ "
            "انگریزی میں سوال کر کے متعلقہ قانونی دفعات بھی دیکھ سکتے ہیں۔"
        )
        return "\n\n".join(parts)

    note = (
        "I can't tell you whether you would win or what you should do in your own case. "
        "A licensed advocate can advise you after hearing the full story."
    )

    if not passages:
        if plan.advice_note:
            return "\n\n".join(parts + [note])
        if not LEGAL_HINT.search(question):
            return "\n\n".join(parts + [
                "I can only help with questions about Pakistani law and legal procedure — "
                "for example your rights when dealing with the police, tenancy, work, "
                "consumer problems, property, tax or family matters. "
                "Try describing your situation in a sentence or two."
            ])
        return "\n\n".join(parts + [
            "I couldn't find a matching section in the law library for your question. "
            "Try different words, or include a section number (e.g. 'section 497 CrPC'). "
            "You can also browse all laws in the Law Library. "
            "For advice on your specific situation, a lawyer is the right person to ask."
        ])

    parts.append(
        "Here are the most relevant sections from the law library. "
        "I'm quoting them as written — not interpreting how a court would apply them to your case."
    )
    for p in passages[:4]:
        parts.append(f"**{p.label}: {p.title}**\n{excerpt(p.text)}")

    if plan.advice_note:
        parts.append(note)

    return "\n\n".join(parts)
