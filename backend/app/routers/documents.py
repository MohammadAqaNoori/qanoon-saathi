"""Module 4: document generator and contract analyzer."""
import re
import uuid
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..ai.provider import AINotEnabled, get_provider
from ..config import get_settings
from ..db import get_db
from ..deps import current_user
from ..documents import analyzer, export
from ..documents.templates import TEMPLATES, blocks_to_text, template_spec, validate
from ..models import User, UserDocument
from ..ratelimit import rate_limit

router = APIRouter(prefix="/api/documents", tags=["documents"])
MAX_DOCS_PER_USER = 200


class GenerateIn(BaseModel):
    kind: str = Field(max_length=40)
    data: dict
    title: str | None = Field(default=None, max_length=120)


class UpdateIn(BaseModel):
    data: dict
    title: str | None = Field(default=None, max_length=120)


class ClauseIn(BaseModel):
    instruction: str = Field(min_length=5, max_length=600)


def doc_out(d: UserDocument, full: bool = True) -> dict:
    out = {"id": str(d.id), "source": d.source, "kind": d.kind, "title": d.title, "created_at": d.created_at}
    if full:
        out["content"] = d.content
        out["analysis"] = d.analysis
        if d.source == "generated":
            t = TEMPLATES.get(d.kind)
            out["data"] = d.data
            out["blocks"] = t.render(d.data) if t else []
    elif d.source == "analysed" and d.analysis:
        out["counts"] = d.analysis.get("counts")
    return out


def _own(db: Session, user: User, doc_id: uuid.UUID) -> UserDocument:
    # Ownership is part of the query: another user's document is simply "not found".
    doc = db.scalar(select(UserDocument).where(UserDocument.id == doc_id, UserDocument.user_id == user.id))
    if not doc:
        raise HTTPException(404, "We couldn't find that document.")
    return doc


def _title_for(kind: str, data: dict, custom: str | None) -> str:
    if custom and custom.strip():
        return custom.strip()
    t = TEMPLATES[kind]
    who = next((data.get(k) for k in ("tenant_name", "deponent_name", "recipient_name", "attorney_name", "employee_name", "applicant_name") if data.get(k)), "")
    return f"{t.title}{' – ' + who if who else ''}"[:120]


@router.get("/templates")
def templates():
    return [template_spec(t) for t in TEMPLATES.values()]


def _clean(kind: str, data: dict):
    t = TEMPLATES.get(kind)
    if not t:
        raise HTTPException(404, "That document type doesn't exist.")
    clean, errors = validate(t, data)
    if errors:
        raise HTTPException(422, detail={"message": "Check the highlighted fields.", "fields": errors})
    return t, clean


@router.post("/generate", status_code=201, dependencies=[Depends(rate_limit("doc-generate", 60, 3600))])
def generate(body: GenerateIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t, clean = _clean(body.kind, body.data)
    count = db.scalar(select(func.count()).select_from(UserDocument).where(UserDocument.user_id == user.id))
    if count >= MAX_DOCS_PER_USER:
        raise HTTPException(409, "Your library is full. Delete some documents first.")
    doc = UserDocument(user_id=user.id, source="generated", kind=t.kind, title=_title_for(t.kind, clean, body.title), data=clean, content=blocks_to_text(t.render(clean)))
    db.add(doc)
    db.commit()
    return doc_out(doc)


@router.get("")
def my_documents(source: Literal["generated", "analysed"] | None = None, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = select(UserDocument).where(UserDocument.user_id == user.id)
    if source:
        q = q.where(UserDocument.source == source)
    return [doc_out(d, full=False) for d in db.scalars(q.order_by(UserDocument.created_at.desc()).limit(limit).offset(offset))]


@router.post("/clause", dependencies=[Depends(rate_limit("doc-clause", 30, 3600))])
def draft_clause(body: ClauseIn, user: User = Depends(current_user)):
    provider = get_provider()
    try:
        return {"clause": provider.draft_clause(body.instruction), "ai": True}
    except AINotEnabled:
        text = re.sub(r"\s+", " ", body.instruction).strip().rstrip(".")
        text = text[0].lower() + text[1:] if text[:2].isupper() is False else text
        return {"clause": f"It is further agreed between the parties that {text}.", "ai": False}


@router.post("/analyze", status_code=201, dependencies=[Depends(rate_limit("doc-analyze", 10, 3600))])
def analyze(file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    limit = get_settings().max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"That file is larger than {get_settings().max_upload_mb} MB.")
    try:
        text = analyzer.extract_text(file.filename or "", data)
    except analyzer.UnreadableDocument as e:
        raise HTTPException(422, str(e))
    result = analyzer.analyse(text)
    try:
        result["ai_summary"] = get_provider().summarise_contract(text)
        result["method"] = "rules+ai"
    except AINotEnabled:
        pass
    name = re.sub(r"[^\w .-]", "", (file.filename or "Contract").rsplit(".", 1)[0])[:90] or "Contract"
    doc = UserDocument(user_id=user.id, source="analysed", kind="contract", title=f"Contract check – {name}", content=text[:100_000], analysis=result)
    db.add(doc)
    db.commit()
    return doc_out(doc)


@router.get("/{doc_id}")
def get_document(doc_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return doc_out(_own(db, user, doc_id))


@router.put("/{doc_id}")
def update_document(doc_id: uuid.UUID, body: UpdateIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    doc = _own(db, user, doc_id)
    if doc.source != "generated":
        raise HTTPException(400, "Only generated documents can be edited.")
    t, clean = _clean(doc.kind, body.data)
    doc.data, doc.content = clean, blocks_to_text(t.render(clean))
    if body.title:
        doc.title = body.title.strip()
    db.commit()
    return doc_out(doc)


@router.delete("/{doc_id}", status_code=204)
def delete_document(doc_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(_own(db, user, doc_id))
    db.commit()


@router.get("/{doc_id}/export")
def export_document(doc_id: uuid.UUID, format: Literal["pdf", "docx"] = "pdf", user: User = Depends(current_user), db: Session = Depends(get_db)):
    doc = _own(db, user, doc_id)
    if doc.source != "generated":
        raise HTTPException(400, "Only generated documents can be exported.")
    blocks = TEMPLATES[doc.kind].render(doc.data)
    if format == "pdf":
        payload, mime = export.to_pdf(doc.title, blocks), "application/pdf"
    else:
        payload, mime = export.to_docx(doc.title, blocks), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    safe = re.sub(r"[^\w.-]+", "_", doc.title)[:80] or "document"
    return Response(payload, media_type=mime, headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(safe)}.{format}"})
