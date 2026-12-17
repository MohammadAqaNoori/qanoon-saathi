"""Rule-based contract analysis.

This is the baseline that works without any AI service: it extracts key terms with patterns and flags
clauses that commonly disadvantage one party. When an LLM provider is enabled (see app/ai/provider.py)
it can add a plain-language summary on top; these rule-based flags stay as a safety net.
"""
import io
import re
import zipfile

MAX_CHARS = 150_000
ALLOWED_EXT = {".pdf", ".docx", ".txt"}
MAGIC = {".pdf": b"%PDF", ".docx": b"PK\x03\x04"}


class UnreadableDocument(Exception):
    pass


def extract_text(filename: str, data: bytes) -> str:
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXT:
        raise UnreadableDocument("Upload a PDF, Word (.docx) or text file.")
    if ext in MAGIC and not data.startswith(MAGIC[ext]):
        raise UnreadableDocument("That file doesn't look like a real " + ext[1:].upper() + " file.")
    try:
        if ext == ".pdf":
            import fitz

            with fitz.open(stream=data, filetype="pdf") as pdf:
                if pdf.page_count > 80:
                    raise UnreadableDocument("This PDF has more than 80 pages. Upload the relevant part.")
                text = "\n".join(page.get_text() for page in pdf)
        elif ext == ".docx":
            import docx

            with zipfile.ZipFile(io.BytesIO(data)) as z:  # guard against zip bombs
                if sum(i.file_size for i in z.infolist()) > 60 * 1024 * 1024:
                    raise UnreadableDocument("This Word file is too large to read.")
            d = docx.Document(io.BytesIO(data))
            text = "\n".join(p.text for p in d.paragraphs)
            for table in d.tables:
                for row in table.rows:
                    text += "\n" + " | ".join(c.text for c in row.cells)
        else:
            text = data.decode("utf-8", errors="replace")
    except UnreadableDocument:
        raise
    except Exception as exc:
        raise UnreadableDocument("We couldn't read that file. Try saving it again as PDF or Word.") from exc
    text = re.sub(r"[ \t]+", " ", text).strip()
    if len(text) < 80:
        raise UnreadableDocument("No readable text found. Scanned pages aren't supported yet; upload a text-based PDF or a Word file.")
    return text[:MAX_CHARS]


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.;:])\s+|\n{2,}|\n(?=\s*(?:\d+[.)]|\([a-z0-9]+\)))", text)
    return [re.sub(r"\s+", " ", p).strip() for p in parts if len(p.strip()) > 25]


AMOUNT = re.compile(r"(?:Rs\.?|PKR|Rupees)\s?[\d,]+(?:\.\d+)?(?:\s?(?:million|lakh|lac|crore|thousand))?", re.I)
DATE = re.compile(r"\b(\d{1,2}(?:st|nd|rd|th)?\s+(?:January|February|March|April|May|June|July|August|September|October|November|December),?\s+\d{4}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4})", re.I)
DURATION = re.compile(r"\b(\d+|one|two|three|six|twelve)\s*\(?\d*\)?\s*(days?|weeks?|months?|years?)\b", re.I)
DEADLINE = re.compile(r"\b(within|not later than|no later than|before|on or before|by)\b[^.;]{0,60}\b(\d+\s*(?:working\s+)?days?|\d+\s*months?|\d{1,2}(?:st|nd|rd|th)?\s+(?:day|of)\b[^.;]{0,30})", re.I)

RISKS = [
    ("high", r"\b(sole|absolute)\s+discretion\b", "One party decides alone", "A clause that lets one side decide anything 'at its sole discretion' leaves the other side without recourse.", "Ask for a reasonableness standard or a notice-and-objection process."),
    ("high", r"terminat\w+[^.]{0,80}(at any time|without (any )?(notice|cause|reason))|without (prior )?notice[^.]{0,60}terminat", "Termination without notice", "One party may end the contract at any time without notice or reason.", "Ask for a written notice period (for example 30 days) and a cure period for breaches."),
    ("high", r"\bindemnif\w+", "Indemnity", "An indemnity makes you pay the other side's losses. If it has no cap or covers their own fault, it can be very costly.", "Limit it to losses caused by your own breach and set a maximum amount."),
    ("high", r"liquidated damages|penalt(y|ies)\b", "Penalty or liquidated damages", "Fixed penalties apply even if the other side lost little. Courts in Pakistan award reasonable compensation only (Contract Act, section 74).", "Check the amount is a genuine pre-estimate of loss and ask for a cap."),
    ("medium", r"auto(matically)?[- ]?renew|renew\w* automatically|deemed (to be )?renewed", "Automatic renewal", "The contract continues on its own unless you cancel in time.", "Note the cancellation deadline and ask for a reminder or a short renewal term."),
    ("medium", r"non[- ]?compet\w+|restraint of trade|shall not (engage|work|carry on)[^.]{0,80}(competitor|similar business)", "Non-compete or restraint", "Limits what work or business you may do later. Section 27 of the Contract Act makes unreasonable restraints void.", "Check the duration, area and activity are narrow and reasonable."),
    ("medium", r"\birrevocabl\w+|non-?refundable|forfeit\w*", "No way back", "Irrevocable, non-refundable or forfeiture terms mean money or rights cannot be recovered.", "Confirm exactly when money is refundable and what triggers forfeiture."),
    ("medium", r"waive[sr]?\b|waiver of", "Waiver of rights", "You may be giving up rights you would normally have.", "Read what is waived and keep any rights you are not willing to lose."),
    ("medium", r"(jurisdiction|courts?|arbitration)[^.]{0,80}(london|singapore|dubai|new york|india|uae|abroad|outside pakistan)", "Foreign court or arbitration", "Disputes must be fought outside Pakistan, which is expensive and difficult.", "Ask for Pakistani courts or arbitration seated in Pakistan."),
    ("medium", r"(no|not|without)[^.]{0,30}liabilit\w+|shall not be (held )?liable|exclud\w+ (all )?liabilit", "Limitation of liability", "One side limits or excludes its responsibility for loss.", "Make sure it does not cover gross negligence, fraud or breach of core duties."),
    ("low", r"unilateral\w*|may (amend|modify|change|vary) (this|these|the)[^.]{0,40}(at any time|from time to time)", "One-sided changes", "One party can change the terms later.", "Require written agreement from both sides for any change."),
]

CHECKS = [
    (r"governing law|laws? of (the )?(islamic republic of )?pakistan|governed by", "No governing law stated", "The contract doesn't say which country's law applies.", "Add a clause naming the laws of Pakistan."),
    (r"arbitrat|jurisdiction|courts? (of|at|in)|dispute", "No dispute-resolution clause", "There is no agreed place or method to resolve disputes.", "Add a clause naming the court or the arbitration process."),
    (r"terminat|expir|cancel", "No termination terms", "The contract does not say how it can end.", "Add notice periods and the reasons either side may end it."),
    (r"signature|signed|in witness|witnesses?", "No signature or witness section", "Nothing shows who signed or who witnessed it.", "Add signature blocks and two witnesses with CNIC numbers."),
]


def analyse(text: str) -> dict:
    sents = sentences(text)
    flat = re.sub(r"\s+", " ", text)

    parties = []
    m = re.search(r"between\s+(.{3,160}?)\s+(?:and|&)\s+(.{3,160}?)(?:[,.(]|\s+hereinafter|\s+\()", flat, re.I)
    if m:
        parties = [m.group(1).strip(" ,"), m.group(2).strip(" ,")]

    amounts = list(dict.fromkeys(a.strip() for a in AMOUNT.findall(flat)))[:12]
    dates = list(dict.fromkeys(d.strip() for d in DATE.findall(flat)))[:12]
    durations = list(dict.fromkeys(" ".join(x) for x in DURATION.findall(flat)))[:10]
    obligations = [s for s in sents if re.search(r"\b(shall|must|agrees? to|undertakes?|is required to|responsible for)\b", s, re.I)][:15]
    deadlines = [s for s in sents if DEADLINE.search(s)][:10]

    risks = []
    for severity, pattern, title, why, advice in RISKS:
        for s in sents:
            if re.search(pattern, s, re.I):
                risks.append({"severity": severity, "title": title, "excerpt": s[:320], "explanation": why, "suggestion": advice})
                break
    missing = [{"severity": "medium", "title": t, "excerpt": None, "explanation": why, "suggestion": adv} for pat, t, why, adv in CHECKS if not re.search(pat, flat, re.I)]
    order = {"high": 0, "medium": 1, "low": 2}
    risks.sort(key=lambda r: order[r["severity"]])
    flags = risks + missing

    first = " ".join(sents[:3])[:500]
    return {
        "word_count": len(flat.split()),
        "summary": first,
        "parties": parties,
        "key_terms": {"amounts": amounts, "dates": dates, "durations": durations},
        "obligations": obligations,
        "deadlines": deadlines,
        "flags": flags,
        "counts": {"high": sum(f["severity"] == "high" for f in flags), "medium": sum(f["severity"] == "medium" for f in flags), "low": sum(f["severity"] == "low" for f in flags)},
        "method": "rules",
        "notice": "This check finds common warning signs with fixed rules. It is not a legal review. Have a lawyer read any contract that matters.",
    }
