"""Load the Know Your Rights content (guides, glossary, quiz, scenarios). Safe to run repeatedly."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.content.rights import load  # noqa: E402
from app.db import SessionLocal  # noqa: E402

if __name__ == "__main__":
    with SessionLocal() as db:
        print("added:", load(db))
