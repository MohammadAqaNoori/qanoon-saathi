#!/usr/bin/env python3
"""Load Pakistani statutes into the Qanoon Saathi database.

Usage (run from the backend/ folder, with DATABASE_URL set or the dev default):

    python scripts/ingest_laws.py /path/to/laws            # parse + load
    python scripts/ingest_laws.py /path/to/laws --dry-run  # parse only, print the quality report
    python scripts/ingest_laws.py /path/to/laws --ocr      # also OCR scanned PDFs (needs tesseract)

Supported inputs: .txt, .pdf (text PDFs, or scanned with --ocr), .docx.
Files are matched to act metadata through `acts_manifest.json` (same folder as this script);
unknown files are loaded with a title guessed from the filename and category "civil", and flagged in the report.

The script is idempotent: re-running updates sections in place (keyed by act + section number).
Section numbers are the thing that must be right, so every run prints a report of gaps and suspicious sections.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import ingest as core  # noqa: E402
from app.ingest import analyse_text, load_manifest, meta_for, read_text, save_act  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--dry-run", action="store_true", help="parse and report, do not touch the database")
    ap.add_argument("--ocr", action="store_true", help="OCR PDFs that have no text layer")
    ap.add_argument("--report", type=Path, help="write the quality report as JSON")
    ap.add_argument("--only", help="only process files whose name matches this regex (handy while tuning one act)")
    ap.add_argument("--max-gap", type=int, default=None, help="largest forward jump in section numbers still treated as the next section (default 12)")
    args = ap.parse_args()

    if args.max_gap:
        core.MAX_GAP = args.max_gap
    manifest = load_manifest()
    files = sorted(p for p in args.folder.rglob("*") if p.suffix.lower() in {".txt", ".pdf", ".docx"} and not p.name.startswith("."))
    if args.only:
        files = [p for p in files if re.search(args.only, p.name, re.I)]
    reports, parsed = [], []
    for f in files:
        text = read_text(f, args.ocr)
        if len(text.strip()) < 500:
            reports.append({"file": f.name, "skipped": "no extractable text (scanned? re-run with --ocr)"})
            continue
        meta = meta_for(f, manifest, text)
        secs, rep = analyse_text(text, meta)
        rep["file"] = f.name
        reports.append(rep)
        if secs:
            parsed.append((meta, secs))

    print(json.dumps(reports, indent=2, ensure_ascii=False))
    if args.report:
        args.report.write_text(json.dumps(reports, indent=2, ensure_ascii=False))
    if args.dry_run:
        return 0

    from app.db import SessionLocal

    with SessionLocal() as db:
        for meta, secs in parsed:
            print(f"loaded {meta['short_name']}: {save_act(db, meta, secs)} sections")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
