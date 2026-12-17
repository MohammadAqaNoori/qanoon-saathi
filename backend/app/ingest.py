"""Statute ingestion core: parse a statute file into numbered sections and save it.

Used by scripts/ingest_laws.py (bulk, from a folder) and by the admin upload screen (one act at a time).
The parser is deliberately rule-based so its mistakes are visible in a quality report rather than hidden.
"""
from __future__ import annotations


import argparse
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path


RANGE = re.compile(r"^\[?\s*(\d{1,3})\s*(?:to|[-–—]{1,3})\s*(\d{1,3})\s*\.?\s*(.*)$", re.I)
HEAD = re.compile(r"^\[?\s*(\d{1,3})\s?(?:(-?[A-Z]{1,3}(?:-[A-Z]{1,2})?)[.,]|(-[1l])[.,]|[.,]|-(?![-–—\d]))\s*(.*)$")
CHAPTER_LINE = re.compile(r"^(CHAPTER|PART)[\s\-–.]*([IVXLC]+(?:-[A-Z])?|\d+[A-Z]?)(?![A-Za-z])[\s\-–.:]*(.*)$", re.I)
CHAPTER = re.compile(r"^(CHAPTER|PART)\b[\s\-–.]*([IVXLC\d]+[A-Za-z]?)?\b(.*)$", re.I)
NOISE = re.compile(
    r"^(\d{1,4}|Page \d+ of \d+|CONSTITUTION OF PAKISTAN|"
    r"(\d+\s*)?(Ins\.|Subs\.|Omitted|Added|Rep\.|Re-numbered|Substituted|Inserted|Deleted)\b.*|"
    r"Sec(tion)?\.? ?[\dA-Z-]+ (subs|ins|added|omitted|rep)\b.*)$",
    re.I,
)
REPEALED = re.compile(r"^\W*(omitted|repealed|rep\.|\[?omitted\]?|\[?repealed\]?)\W*$", re.I)


def is_repealed(sec: "Sec") -> bool:
    body = sec.body
    return len(body) < 90 and bool(re.search(r"omit|emit|repeal|\brep\.", body + " " + sec.title, re.I))
HEAD_NOPUNCT = re.compile(r"^(\d{1,3})\s+([A-Z][a-z]+[^:]{8,200}:.*)$")
MAX_GAP = 12  # a real next section is never more than this far ahead (omitted runs are not always printed)


@dataclass
class Sec:
    no: str
    num: int
    suffix: str
    chapter: object  # (part, chapter) labels while parsing; a display string after finalise()
    title: str = ""
    lines: list[str] = field(default_factory=list)
    pass_no: int = 0
    heading_only: bool = False  # True while the text so far is only a (possibly wrapped) heading

    @property
    def key(self):
        return (self.num, self.suffix)

    @property
    def body(self) -> str:
        return clean_body("\n".join(self.lines))


def clean_body(text: str) -> str:
    text = text.replace("―", "“").replace("‖", "”")
    text = re.sub(r"[ \t]+", " ", text)
    # Join hard-wrapped lines into paragraphs; keep breaks before clause markers like (1), (a), (i).
    out: list[str] = []
    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            if out and out[-1] != "":
                out.append("")
            continue
        starts_clause = re.match(r"^(\(\w{1,4}\)|\d+\.|[A-Z]\.)\s", line) or re.match(r"^(Provided|Explanation|Illustration)\b", line)
        if out and out[-1] != "" and not starts_clause:
            out[-1] += " " + line
        else:
            if out and out[-1] == "" and not starts_clause:
                pass
            out.append(line)
    return "\n".join(out).strip()


def clean_title(t: str) -> str:
    t = re.sub(r"\.{3,}.*$", "", t)  # table-of-contents dot leaders and page numbers
    t = re.sub(r"\s+\(1\)\s.*$", "", t)  # a heading that ran into the first sub-section
    t = re.sub(r"\s*\[[^\]]*$", "", t)  # drop an unclosed "[10A. For the…" amendment bracket
    t = re.sub(r"\s+", " ", t).strip(" .:-–—_[]")
    return t if len(t) <= 160 else t[:157].rsplit(" ", 1)[0] + "…"


def read_text(path: Path, ocr: bool) -> str:
    ext = path.suffix.lower()
    if ext == ".txt":
        return path.read_text(encoding="utf-8", errors="replace")
    if ext == ".docx":
        import docx  # python-docx

        return "\n".join(p.text for p in docx.Document(str(path)).paragraphs)
    if ext == ".pdf":
        text = pdf_text(path)
        if len(text.strip()) < 500 and ocr:
            return ocr_pdf(path)
        return text
    return ""


def pdf_text(path: Path) -> str:
    try:
        import fitz  # PyMuPDF: `pip install pymupdf`, no system packages needed

        with fitz.open(path) as doc:
            return "\n".join(page.get_text() for page in doc)
    except ImportError:
        return subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True).stdout


def ocr_pdf(path: Path) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", "200", "-png", str(path), f"{tmp}/p"], check=True)
        parts = []
        for img in sorted(Path(tmp).glob("p-*.png")):
            parts.append(subprocess.run(["tesseract", str(img), "-", "-l", "eng"], capture_output=True, text=True).stdout)
        return "\n".join(parts)


def parse_sections(text: str) -> tuple[list[Sec], list[str]]:
    """Split statute text into sections.

    A line counts as a new section heading only if its number follows on from the previous one
    (monotonic, small gap). That rejects numbered list items inside a section. The text is usually
    parsed in more than one pass (table of contents, then body); the longest version of each section wins.
    """
    notes: list[str] = []
    part: str | None = None
    chapter: str | None = None
    chapter_titles: dict[tuple, str] = {}
    cur: Sec | None = None
    last: tuple[int, str] | None = None  # number of the last heading accepted, ranges included
    pass_no = 0
    found: list[Sec] = []
    lines = text.replace("\r", "").split("\n")
    i = 0
    while i < len(lines):
        raw = lines[i].strip()
        i += 1
        if not raw or NOISE.match(raw):
            continue
        cm = CHAPTER_LINE.match(raw)
        if cm and len(raw) < 90 and "[" not in raw and (raw.isupper() or re.match(r"^(CHAPTER|PART)[\s\-–.]*([IVXLC]+|\d+)\s*([.–-]|$)", raw, re.I)):
            label = f"{cm.group(1).title()} {cm.group(2).upper()}"
            title = re.sub(r"\s*\.{3,}.*$", "", cm.group(3)).strip(" -–—.:[]")
            if not re.search(r"[A-Za-z]{3}", title):
                title = ""
            nxt = lines[i].strip() if i < len(lines) else ""
            if not title and nxt and nxt.isupper() and len(nxt) < 100 and not HEAD.match(nxt):
                title = nxt  # the title is on the following line
                second = lines[i + 1].strip() if i + 1 < len(lines) else ""
                if second.isupper() and len(second) < 60 and not HEAD.match(second) and not CHAPTER_LINE.match(second):
                    title += " " + lines[i + 1].strip()  # ...and wraps onto a second line
            if cm.group(1).upper() == "PART":
                part, chapter = label, None
                if title:
                    chapter_titles[(None, label)] = title
            else:
                chapter = label
                if title:
                    chapter_titles[(part, label)] = title  # the body comes after the table of contents, so it wins
            continue
        rm = RANGE.match(raw)
        if rm and int(rm.group(2)) > int(rm.group(1)) and _follows(cur, last, int(rm.group(1)), ""):
            # "206 to 220. (Omitted)": jump the numbering forward without creating sections.
            last = (int(rm.group(2)), "")
            notes.append((int(rm.group(1)), int(rm.group(2))))
            cur = Sec(f"{rm.group(1)}-{rm.group(2)}", int(rm.group(2)), "", None)
            continue
        raw = _fix_ocr_number(raw)
        m = HEAD.match(raw)
        if m is None and last is not None:
            nm = HEAD_NOPUNCT.match(raw)  # "471 Person acquitted ...: (1)" (full stop lost in the scan)
            if nm and int(nm.group(1)) == last[0] + 1:
                m = HEAD.match(f"{nm.group(1)}. {nm.group(2)}")
        if m and re.match(r"^\[?\s*\d{1,3}\s*,\s*\d", raw):
            m = None  # "352, 355, 358 ..." is a table of section numbers, not a heading
        if m:
            suffix = (m.group(2) or ("I" if m.group(3) else "")).replace("-", "")  # "265-1." is an OCR slip for 265-I
            num, rest = int(m.group(1)), m.group(4).strip()
            ok_start = rest == "" or rest[0].isupper() or rest[0] in "([“\"‘_–—-" or rest[0].isdigit()
            if not ok_start and rest[0].islower() and last is not None:
                ok_start = num == last[0] + 1 and suffix == ""  # OCR dropped the capital letter
            if ok_start and _follows(cur, last, num, suffix):
                no = f"{num}{('-' + suffix) if suffix else ''}"
                if cur and cur.key == (num, suffix) and cur.heading_only:
                    # Constitution style: heading line, then "210. (1) ..." repeats the number. The first
                    # occurrence was the title; start the body with the repeated line's remainder.
                    cur.title = clean_title(" ".join(cur.lines))
                    cur.lines = [rest]
                    cur.heading_only = False
                    continue
                if num == 1 and suffix == "" and last is not None and last[0] > 3:
                    pass_no += 1  # numbering restarted: table of contents -> body -> schedules
                    part = chapter = None
                cur = Sec(no, num, suffix, (part, chapter), pass_no=pass_no)
                last = (num, suffix)
                found.append(cur)
                _split_heading(cur, rest)
                continue
        if cur is not None:
            if re.search(r"\.{5,}", raw):
                continue  # a table-of-contents line, not statute text
            if cur.heading_only and raw.startswith("("):
                cur.heading_only = False
            cur.lines.append(raw)
    # The pass with the most statute text is the body of the Act. Other passes (table of contents, schedules)
    # may only fill numbers the body pass missed, and only with real text, so schedule items numbered
    # 1, 2, 3 can never overwrite sections.
    totals: dict[int, int] = {}
    for sec in found:
        totals[sec.pass_no] = totals.get(sec.pass_no, 0) + len(sec.body)
    if not totals:
        return [], notes
    main_pass = max(totals, key=totals.get)
    best: dict[tuple[int, str], Sec] = {}
    for sec in found:
        if sec.pass_no == main_pass:
            prev = best.get(sec.key)
            if prev is None or len(sec.body) > len(prev.body):
                best[sec.key] = sec
    for sec in found:
        if sec.pass_no != main_pass and sec.key not in best and len(sec.body) >= 60:
            best[sec.key] = sec
    # Take titles from the table of contents when the body heading carried none.
    toc_titles = {sec.key: sec.title for sec in found if sec.pass_no != main_pass and sec.title}
    for key, sec in best.items():
        if not sec.title and key in toc_titles:
            sec.title = toc_titles[key]
    def label(key):
        name = key[1]
        return f"{name} — {chapter_titles[key].title()}" if chapter_titles.get(key) else name

    for sec in best.values():
        part_l, chap_l = sec.chapter if isinstance(sec.chapter, tuple) else (None, None)
        parts = []
        if part_l:
            parts.append(label((None, part_l)))
        if chap_l:
            parts.append(label((part_l, chap_l)))
        sec.chapter = ", ".join(parts) if parts else None
    return sorted(best.values(), key=lambda s: s.key), notes


def _fix_ocr_number(line: str) -> str:
    """Scans turn digits into letters ("4l7." for "417."). Repair only the leading number token."""
    m = re.match(r"^(\[?\s*)([0-9lIOo]{2,3})([A-Z-]*[.,\-])(.*)$", line)
    if m and re.search(r"\d", m.group(2)) and re.search(r"[lIOo]", m.group(2)):
        fixed = m.group(2).replace("l", "1").replace("I", "1").replace("O", "0").replace("o", "0")
        return f"{m.group(1)}{fixed}{m.group(3)}{m.group(4)}"
    return line


def _follows(cur: Sec | None, last: tuple[int, str] | None, num: int, suffix: str) -> bool:
    if last is None:
        return num == 1 and suffix == ""
    if num == 1 and suffix == "" and last[0] > 3:
        return True  # a new pass over the text (table of contents -> body)
    if num == last[0]:
        same_open = cur is not None and cur.key == (num, suffix) and cur.heading_only
        return suffix > last[1] or (suffix == last[1] and same_open)
    return last[0] < num <= last[0] + MAX_GAP


def _split_heading(sec: Sec, rest: str) -> None:
    """Split 'Title: body…' / 'Title.—body…' / 'Title' (title only) heading lines."""
    rest = re.sub(r"\s*\.{4,}.*$", "", rest).strip()  # table-of-contents leader dots and page number
    if re.match(r"^\[?\s*(omitted|repealed|rep\.)", rest, re.I):
        sec.title = "Omitted"
        sec.lines.append(rest)
        return
    m = re.match(r"^(.{3,250}?)(?:\s*[:：]-?\s*|\.\s*[_—–-]{1,}\s*|\.\s*[—–-]\s*)(.*)$", rest)
    if m and not re.match(r"^\(\w+\)$", m.group(1)):
        sec.title = clean_title(m.group(1))
        if m.group(2):
            sec.lines.append(m.group(2))
    else:
        sec.title = ""
        sec.heading_only = True
        sec.lines.append(rest)


def finalise(secs: list[Sec]) -> list[Sec]:
    out = []
    for s in secs:
        if not s.title:
            first = s.body.split("\n", 1)[0]
            s.title = clean_title(first[:120]) or f"Section {s.no}"
        out.append(s)
    return out


def quality_report(name: str, secs: list[Sec], omitted: list[tuple[int, int]] = ()) -> dict:
    nums = sorted({s.num for s in secs})
    skipped = {n for lo, hi in omitted for n in range(lo, hi + 1)}
    gaps = [n for n in range(1, (nums[-1] if nums else 0) + 1) if n not in nums and n not in skipped]
    short = [s.no for s in secs if len(s.body) < 40 and not is_repealed(s)]
    repealed = [s.no for s in secs if is_repealed(s)]
    return {"act": name, "sections": len(secs), "highest": nums[-1] if nums else 0, "missing_numbers": gaps[:80], "missing_count": len(gaps), "very_short": short[:80], "repealed_or_omitted": len(repealed)}


def load_manifest() -> list[dict]:
    path = Path(__file__).resolve().parent.parent / "scripts" / "acts_manifest.json"
    return json.loads(path.read_text()) if path.exists() else []


FOLDER_CATEGORY = {"arms": "criminal", "fbr": "tax", "fia": "immigration", "immigration": "immigration", "nadra": "immigration", "passport": "immigration", "secp": "corporate", "tax": "tax"}
TITLE_LINE = re.compile(r"\b(ACT|ORDINANCE|RULES|ORDER|REGULATIONS|CODE|CONSTITUTION)\b", re.I)


def meta_for(path: Path, manifest: list[dict], text: str = "") -> dict:
    for entry in manifest:
        if re.search(entry["match"], path.name, re.I):
            return entry
    # Unknown file: guess the title from the first lines of the text, the category from the folder name.
    title = ""
    for line in text.split("\n")[:25]:
        line = re.sub(r"\s+", " ", line).strip()
        if 8 < len(line) < 120 and TITLE_LINE.search(line) and not line.islower():
            title = line.title().replace("Of ", "of ").replace("And ", "and ")
            break
    if not title:
        stem = re.sub(r"[-_.]+", " ", re.sub(r"\.(pdf|txt|docx)+$", "", path.name, flags=re.I)).strip()
        title = re.sub(r"^[0-9a-f]{8}\s", "", stem).title()
    year = re.search(r"\b(1[89]\d\d|20[0-2]\d)\b", title + " " + path.name)
    category = "civil"
    for part in [p.lower() for p in path.parts]:
        for key, cat in FOLDER_CATEGORY.items():
            if key in part:
                category = cat
    return {"short_name": title[:60], "title": title, "year": int(year.group(1)) if year else None, "category": category, "guessed": True}


def cut_schedules(text: str) -> str:
    """Schedules reuse the numbers 1, 2, 3… so stop before the first schedule that sits in the second half of the file."""
    for m in re.finditer(r"^\W*(THE\s+)?(FIRST\s+)?SCHEDULE\W*$", text, re.I | re.M):
        if m.start() > len(text) * 0.5:
            return text[: m.start()]
    return text




def analyse_text(text: str, meta: dict) -> tuple[list[Sec], dict] | tuple[None, dict]:
    """Apply manifest fixes, parse, and build the quality report. Returns (sections, report) or (None, skipped-report)."""
    for fix in meta.get("text_fixes", []):  # manual corrections for typos in the source file
        text = re.sub(fix["find"], fix["replace"], text, flags=re.M)
    if meta.get("stop_at_last"):  # explicit override, e.g. the Constitution's Annex
        hits = [m.start() for m in re.finditer(meta["stop_at_last"], text, re.M)]
        if hits:
            text = text[: hits[-1]]
    elif meta.get("cut_schedules"):
        text = cut_schedules(text)  # opt-in: schedules are normally separated out by the pass logic
    secs, omitted = parse_sections(text)
    secs = finalise(secs)
    if len(secs) < 5:
        return None, {"skipped": f"only {len(secs)} sections found; probably not a statute (or the layout needs a parser tweak)"}
    rep = quality_report(meta["short_name"], secs, omitted)
    secs = [s for s in secs if not is_repealed(s)]  # repealed / omitted sections are not loaded
    if meta.get("guessed"):
        rep["warning"] = "act metadata guessed from the filename; add it to acts_manifest.json"
    return secs, rep


def save_act(db, meta: dict, secs: list[Sec]) -> int:
    """Create or update an act and its sections (keyed by act + section number). Returns the number of sections."""
    from sqlalchemy import select

    from .models import Act, Section

    act = db.scalar(select(Act).where(Act.short_name == meta["short_name"]))
    if not act:
        act = Act(short_name=meta["short_name"], title=meta["title"], year=meta.get("year"), category=meta["category"], description=meta.get("description"))
        db.add(act)
        db.flush()
    else:
        act.title, act.year, act.category = meta["title"], meta.get("year"), meta["category"]
        act.version += 1
    existing = {s.section_no: s for s in db.scalars(select(Section).where(Section.act_id == act.id))}
    keep = {s.no for s in secs}
    for stale_no, stale in existing.items():
        if stale_no not in keep:
            db.delete(stale)  # section no longer present in the source (e.g. a parser fix)
    for pos, s in enumerate(secs):
        row = existing.get(s.no)
        if row:
            row.chapter, row.title, row.body, row.position = s.chapter, s.title, s.body or "[Omitted or repealed]", pos
        else:
            db.add(Section(act_id=act.id, chapter=s.chapter, section_no=s.no, position=pos, title=s.title, body=s.body or "[Omitted or repealed]"))
    db.commit()
    return len(secs)
