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

# Broad hint that this is a legal question
LEGAL_HINT = re.compile(
    r"\b(law|legal|section|article|court|police|fir|bail|arrest|rent|tenant|landlord"
    r"|salary|employer|contract|divorce|khula|custody|inherit\w*|property|fraud|cheque"
    r"|consumer|refund|harass\w*|cyber|complain\w*|right|rights|lawyer|case|notice|sue"
    r"|crime|offence|punish\w*|penalty|marriage|nikah|tax|passport|cnic|nadra"
    r"|murder|theft|assault|evidence|witness|deed|registration|stamp|trademark"
    r"|company|partner|labour|worker|wage|dismiss|terminat\w*|gratuity|eobi"
    r"|marry|married|husband|wife|dower|mehr|maintenance|divorce|talaq|khula"
    r"|age|minor|guardian|inherit|will|succession|heir|property|land|plot"
    r"|bail|arrest|fir|police|court|judge|sentence|punishment|penalty"
    r"|contract|agreement|breach|damages|sue|notice|legal)\b", re.I)

# Yes/no question detection
YES_NO_Q = re.compile(
    r"^(can|may|is it|are|is|could|would|do|does|am i|is a|is an|will|shall|must|are women|is it legal|is it allowed)\b",
    re.I)

# Urdu character range
ARABIC = re.compile(r"[؀-ۿ]")

# ── Roman Urdu → English legal term map ──────────────────────────────────────
# When a user types in Roman Urdu (e.g. "zamanat", "talaq", "kiraya"),
# we append the English equivalents so full-text search finds the right sections.
URDU_TERMS = {
    "nikah": "marriage", "talaq": "divorce dissolution", "khula": "dissolution marriage",
    "mehr": "dower", "haq mehr": "dower marriage", "nafqa": "maintenance",
    "naan nafqa": "maintenance wife", "iddah": "divorce period", "iddat": "divorce period",
    "qatl": "murder culpable homicide", "qatl e amd": "murder intentional",
    "chor": "theft robbery", "daka": "robbery dacoity", "dacoiti": "dacoity robbery",
    "rishwat": "bribery gratification", "dhoka": "cheating fraud dishonestly",
    "tashadud": "hurt assault", "gaali": "defamation", "tohmat": "defamation",
    "zamanat": "bail", "giraftari": "arrest", "rehand": "remand",
    "muqadma": "case suit", "adalat": "court", "polis": "police",
    "darkhast": "application", "shikayat": "complaint",
    "zameen": "land immovable property", "ghar": "premises house property",
    "makan": "premises house", "kiraya": "rent tenancy",
    "intiqal": "mutation transfer", "fard": "land record",
    "registry": "registration deed",
    "naukri": "employment job", "mazdoor": "workman employee",
    "tankhwah": "wages salary", "barkhargi": "dismissal termination",
    "waqil": "lawyer advocate", "qanoon": "law statute",
    "saza": "punishment penalty sentence", "jurm": "crime offence",
    "shohar": "husband marriage", "biwi": "wife marriage",
    "wirasat": "inheritance succession", "wasiyat": "will testament",
    "dastoor": "constitution", "azaadi": "freedom rights",
    "insaaf": "justice", "hukumat": "government state",
    "beti": "daughter inheritance", "baap": "father guardian",
    "jageer": "property land immovable",
}


def _translate_urdu_terms(text: str) -> str:
    """Append English equivalents for any Roman Urdu legal terms found in the text."""
    lower = text.lower()
    additions = []
    for urdu, english in URDU_TERMS.items():
        if urdu in lower:
            additions.extend(english.split())
    if additions:
        return text + " " + " ".join(dict.fromkeys(additions))
    return text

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
    "not", "but", "its", "our", "your", "my", "do", "man", "woman", "person",
    "people", "pakistan", "pakistani",
}

# Everyday words -> legal vocabulary (first 5 chars of key matched)
SYNONYMS = {
    # tenancy
    "landl": ["ejectment", "tenancy", "premises", "possession"],
    "tenan": ["ejectment", "tenancy", "premises", "lease"],
    "evict": ["ejectment", "tenancy", "premises"],
    "rent":  ["tenancy", "premises", "lease", "rent"],
    # employment
    "fired": ["dismissal", "termination", "employment", "workman"],
    "dismi": ["dismissal", "termination", "employment"],
    "termi": ["termination", "dismissal", "notice"],
    "salar": ["wages", "payment", "employment"],
    "wages": ["wages", "payment", "employer"],
    "boss":  ["employer", "employment"],
    "emplo": ["employer", "employment", "workman"],
    # finance
    "chequ": ["cheque", "dishonour", "dishonestly"],
    "bounc": ["cheque", "dishonour"],
    # family / marriage
    "marri": ["marriage", "nikah", "dower", "dissolution", "Muslim Family Laws"],
    "marry": ["marriage", "nikah", "dower", "dissolution"],
    "divor": ["dissolution", "talaq", "marriage", "khula"],
    "khula": ["dissolution", "marriage", "khula"],
    "husba": ["marriage", "wife", "maintenance"],
    "maint": ["maintenance", "wife", "family"],
    "custo": ["guardian", "custody", "minor", "guardianship"],
    "nikah": ["marriage", "nikah", "dower", "Muslim Family Laws"],
    "dower": ["dower", "mehr", "marriage", "Muslim Family Laws"],
    "mehr":  ["dower", "mehr", "marriage"],
    "talaq": ["talaq", "divorce", "dissolution", "marriage"],
    "widow": ["widow", "succession", "inheritance", "heir"],
    "age":   ["age", "minor", "majority", "child", "marriage"],
    "minor": ["minor", "guardian", "age", "child"],
    "child": ["minor", "child", "guardian", "marriage"],
    # crime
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
    "bribe": ["gratification", "corruption", "public servant"],
    # property / succession
    "inher": ["succession", "inheritance", "heir", "estate"],
    "plot":  ["immovable", "possession", "transfer", "property"],
    "land":  ["immovable", "possession", "transfer", "property"],
    "deed":  ["transfer", "registration", "stamp", "property"],
    "mutan": ["mutation", "revenue", "land", "transfer"],
    "stamp": ["stamp", "duty", "instrument", "registration"],
    "regis": ["registration", "document", "deed", "transfer"],
    # business
    "refun": ["consumer", "defective", "goods", "refund"],
    "defec": ["consumer", "defective", "goods"],
    "tax":   ["income", "tax", "assessment", "return"],
    "compa": ["company", "director", "shareholder"],
    "loan":  ["debt", "repayment", "contract"],
    "contr": ["contract", "agreement", "breach"],
    "trade": ["trademark", "mark", "registration", "goods"],
    "copyr": ["copyright", "author", "work", "publication"],
    "gratuity": ["gratuity", "service", "employee", "termination"],
    "worke": ["workman", "employee", "employer", "wages"],
    "labou": ["workman", "employment", "wages", "factory"],
    "busin": ["company", "partnership", "contract", "trade"],
    "partn": ["partnership", "firm", "partner", "agreement"],
    "threa": ["criminal intimidation", "threat", "intimidation"],
}

# Topic → preferred act short names (used to boost retrieval for topic queries)
TOPIC_ACTS = {
    "marriage":  ["MFLO", "Family Courts Act", "Child Marriage Restraint Act"],
    "marry":     ["MFLO", "Family Courts Act", "Child Marriage Restraint Act"],
    "nikah":     ["MFLO", "Family Courts Act"],
    "divorce":   ["MFLO", "Family Courts Act", "Dissolution of Muslim Marriages Act"],
    "khula":     ["MFLO", "Family Courts Act", "Dissolution of Muslim Marriages Act"],
    "talaq":     ["MFLO", "Family Courts Act"],
    "custody":   ["Family Courts Act", "Guardians and Wards Act"],
    "guardian":  ["Guardians and Wards Act", "Family Courts Act"],
    "murder":    ["PPC"],
    "bail":      ["CrPC"],
    "fir":       ["CrPC"],
    "arrest":    ["CrPC", "Constitution"],
    "tenant":    ["Islamabad Rent Ordinance", "West Pakistan Rent Ordinance"],
    "landlord":  ["Islamabad Rent Ordinance", "West Pakistan Rent Ordinance"],
    "evict":     ["Islamabad Rent Ordinance", "West Pakistan Rent Ordinance"],
    "worker":    ["Industrial Relations Act"],
    "wages":     ["Industrial Relations Act"],
    "labour":    ["Industrial Relations Act"],
    "trademark": ["Trade Marks Ordinance"],
    "copyright": ["Copyright Ordinance"],
    "company":   ["Companies Act"],
    "tax":       ["Income Tax Ordinance", "Sales Tax Act"],
    "contract":  ["Contract Act"],
    "property":  ["Transfer of Property Act", "Registration Act"],
    "stamp":     ["Stamp Act"],
    "cyber":     ["PECA"],
    "online":    ["PECA"],
    "consumer":  ["Punjab Consumer Protection Act", "Drugs Act"],
    "drugs":     ["Drugs Act"],
    "arms":      ["Arms Act"],
    "weapon":    ["Arms Act"],
    "gun":       ["Arms Act"],
    "limitation": ["Limitation Act"],
    "appeal":    ["CPC", "Limitation Act"],
    "suit":      ["CPC"],
    "civil":     ["CPC"],
    "succession": ["Succession Act", "Muslim Personal Law Act"],
    "inherit":   ["Succession Act", "Muslim Personal Law Act", "MFLO"],
    "will":      ["Succession Act"],
    "arbitration": ["Arbitration Act"],
    "hindu":     ["Hindu Marriage Act"],
    "zina":      ["Zina Ordinance", "PPC"],
    "shariat":   ["Muslim Personal Law Act", "MFLO"],
}


@dataclass
class Plan:
    safety: str | None = None
    refuse: str | None = None
    advice_note: bool = False
    urdu: bool = False
    suggestions: list = field(default_factory=list)
    is_yes_no: bool = False


def guard(question: str) -> Plan:
    p = Plan()
    letters = re.sub(r"\s", "", question)
    if letters and len(ARABIC.findall(letters)) / len(letters) > 0.3:
        p.urdu = True
    # Also detect Roman Urdu by checking for common terms
    if not p.urdu:
        q_lower = question.lower()
        urdu_hits = sum(1 for term in URDU_TERMS if term in q_lower)
        if urdu_hits >= 2:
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
    if YES_NO_Q.match(question.strip()):
        p.is_yes_no = True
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


def _preferred_acts(question: str, db: Session) -> list:
    """Return act IDs that should be preferred for this question topic."""
    q_lower = question.lower()
    preferred = []
    for topic, act_names in TOPIC_ACTS.items():
        if topic in q_lower:
            for name in act_names:
                rows = db.execute(
                    select(Act.id).where(Act.short_name.ilike(f"%{name}%"), Act.is_active)
                ).all()
                preferred.extend(r[0] for r in rows)
    return list(dict.fromkeys(preferred))


def retrieve(db: Session, question: str, limit: int = 5) -> list[Passage]:
    # Translate Roman Urdu terms to English equivalents before all search passes
    question = _translate_urdu_terms(question)
    found: dict = {}

    # Pass 0: topic-based act preference — get sections from the right acts first
    preferred_act_ids = _preferred_acts(question, db)
    if preferred_act_ids:
        words = _words(question)
        if words:
            loose = expand(words)
            ts_str = _safe_tsquery(loose, " | ")
            if ts_str:
                try:
                    tsq = func.to_tsquery("english", ts_str)
                    score = (
                        func.ts_rank_cd(Section.search, tsq, 32)
                        + 3 * func.ts_rank(func.to_tsvector("english", Section.title), tsq)
                    )
                    rows = db.execute(
                        select(Section, Act)
                        .join(Act, Act.id == Section.act_id)
                        .where(
                            Act.is_active,
                            Act.id.in_(preferred_act_ids),
                            Section.search.op("@@")(tsq),
                        )
                        .order_by(score.desc())
                        .limit(limit)
                    ).all()
                    for s, a in rows:
                        found.setdefault(s.id, (s, a))
                except Exception:
                    pass

        # Also get the first section of each preferred act as context
        if len(found) < 2:
            for act_id in preferred_act_ids[:2]:
                rows = db.execute(
                    select(Section, Act)
                    .join(Act, Act.id == Section.act_id)
                    .where(Section.act_id == act_id, Act.is_active)
                    .order_by(Section.position)
                    .limit(2)
                ).all()
                for s, a in rows:
                    found.setdefault(s.id, (s, a))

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
                continue

    # Pass 3: trigram fallback if still empty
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


def excerpt(text: str, n: int = 500) -> str:
    t = re.sub(r"\s+", " ", text).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def _short_title(text: str, n: int = 160) -> str:
    t = re.sub(r"\s+", " ", text).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def compose(question: str, plan: Plan, passages: list[Passage]) -> str:
    """
    Deterministic answer used when no LLM is attached.
    For yes/no questions: provides a direct answer with reasoning from retrieved sections.
    For other questions: quotes the most relevant sections with context.
    """
    parts = []
    if plan.safety:
        parts.append(plan.safety)

    if plan.urdu:
        # We searched using translated terms — show results with Urdu guidance
        if passages:
            parts.append(
                "آپ کے سوال سے متعلق قانونی دفعات یہ ہیں۔ "
                "یہ قانون کا متن انگریزی میں ہے — اردو رہنمائی کے لیے 'اپنے حقوق جانیں' سیکشن دیکھیں۔"
            )
            for i, p in enumerate(passages[:4], 1):
                parts.append(f"**[{i}] {p.label} — {p.title}**\n\n{excerpt(p.text)}")
            parts.append(
                "⚠️ یہ عمومی قانونی معلومات ہے، آپ کے مقدمے کا قانونی مشورہ نہیں۔ "
                "اپنے مسئلے کے لیے کسی وکیل سے رجوع کریں۔"
            )
            return "\n\n".join(parts)
        else:
            parts.append(
                "آپ نے اردو میں سوال کیا ہے۔ متعلقہ دفعات نہیں ملیں — "
                "انگریزی میں سوال کریں یا 'قانون لائبریری' میں تلاش کریں۔\n\n"
                "'اپنے حقوق جانیں' سیکشن میں اردو رہنمائی اور لغت موجود ہے۔"
            )
            return "\n\n".join(parts)

    note = (
        "⚠️ This is general legal information from the law library, not advice for your specific case. "
        "For advice on your situation, speak to a licensed advocate."
    )

    if not passages:
        if plan.advice_note:
            return "\n\n".join(parts + [note])
        if not LEGAL_HINT.search(question):
            return "\n\n".join(parts + [
                "I can answer questions about Pakistani law — for example about marriage, "
                "divorce, criminal offences, tenancy, employment, contracts, property, "
                "consumer rights, cyber crime, tax or constitutional rights.\n\n"
                "Try rephrasing your question. For example: \"What is the legal age for marriage in Pakistan?\" "
                "or \"What is the punishment for murder under PPC?\""
            ])
        return "\n\n".join(parts + [
            "I couldn't find a matching section in the law library for your question.\n\n"
            "**Try:**\n"
            "- More specific words (e.g. \"marriage age\" instead of \"can I marry\")\n"
            "- Include a section number (e.g. \"section 302 PPC\" or \"article 25 Constitution\")\n"
            "- Browse the **Law Library** to search all 3,400+ sections directly\n\n"
            "For advice on your own case, a lawyer is the right person to ask."
        ])

    # Build structured answer
    if plan.is_yes_no and passages:
        # Give a direct answer format for yes/no questions
        parts.append(
            "📋 **Based on Pakistani law, here is what the relevant statutes say:**\n\n"
            "*(This is what the law says as written — a court applies it to specific facts. "
            "For your situation, consult a lawyer.)*"
        )
        for i, p in enumerate(passages[:4], 1):
            parts.append(
                f"**[{i}] {p.label} — {p.title}**\n\n"
                f"{excerpt(p.text)}"
            )
    else:
        parts.append(
            "📚 **Here are the most relevant sections from the Pakistani law library:**"
        )
        for i, p in enumerate(passages[:4], 1):
            parts.append(
                f"**[{i}] {p.label} — {p.title}**\n\n"
                f"{excerpt(p.text)}"
            )

    parts.append(note)
    if plan.advice_note:
        parts.append(
            "I can't tell you what will happen in your case or whether you will win. "
            "A licensed advocate can advise you after hearing the full story."
        )

    return "\n\n".join(parts)
