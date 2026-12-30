"""Module 2: legal assistant chat. Streams answers; every answer carries its sources."""
import json
import re
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..ai.provider import AINotEnabled, get_provider
from ..chat.engine import MAX_QUESTION, compose, guard, retrieve
from ..db import SessionLocal, get_db
from ..deps import citizen_only, current_user
from ..models import Chat, ChatMessage, User
from ..ratelimit import rate_limit

router = APIRouter(prefix="/api/chats", tags=["chat"])
MAX_CHATS, MAX_MESSAGES = 100, 200


def msg_out(m: ChatMessage) -> dict:
    cites = m.citations or []
    return {"id": str(m.id), "role": m.role, "content": m.content, "sources": [c for c in cites if c.get("kind") == "section"], "suggestions": [c for c in cites if c.get("kind") != "section"],
            "rating": m.rating, "flagged": m.flagged, "created_at": m.created_at}


def _chat(db: Session, user: User, cid: uuid.UUID) -> Chat:
    c = db.scalar(select(Chat).where(Chat.id == cid, Chat.user_id == user.id))  # ownership in the query
    if not c:
        raise HTTPException(404, "We couldn't find that conversation.")
    return c


@router.get("")
def list_chats(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": str(c.id), "title": c.title, "updated_at": c.updated_at} for c in db.scalars(select(Chat).where(Chat.user_id == user.id).order_by(Chat.updated_at.desc()).limit(MAX_CHATS))]


@router.post("", status_code=201)
def new_chat(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if db.scalar(select(func.count()).select_from(Chat).where(Chat.user_id == user.id)) >= MAX_CHATS:
        raise HTTPException(409, "You have reached the limit of 100 conversations. Delete some first.")
    c = Chat(user_id=user.id)
    db.add(c)
    db.commit()
    return {"id": str(c.id), "title": c.title}


@router.get("/{cid}")
def get_chat(cid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = _chat(db, user, cid)
    msgs = db.scalars(select(ChatMessage).where(ChatMessage.chat_id == c.id).order_by(ChatMessage.created_at)).all()
    return {"id": str(c.id), "title": c.title, "messages": [msg_out(m) for m in msgs]}


class Rename(BaseModel):
    title: str = Field(min_length=1, max_length=80)


@router.patch("/{cid}")
def rename(cid: uuid.UUID, body: Rename, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = _chat(db, user, cid)
    c.title = body.title.strip()
    db.commit()
    return {"id": str(c.id), "title": c.title}


@router.delete("/{cid}", status_code=204)
def delete_chat(cid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = _chat(db, user, cid)
    db.query(ChatMessage).filter(ChatMessage.chat_id == c.id).delete()
    db.delete(c)
    db.commit()


class Ask(BaseModel):
    content: str = Field(min_length=2, max_length=MAX_QUESTION)
    language: str = Field(default="en", pattern="^(en|ur)$")


def sse(event: str, data) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/{cid}/messages", dependencies=[Depends(rate_limit("chat", 30, 600))])
def ask(cid: uuid.UUID, body: Ask, user: User = Depends(current_user), db: Session = Depends(get_db)):
    chat = _chat(db, user, cid)
    if db.scalar(select(func.count()).select_from(ChatMessage).where(ChatMessage.chat_id == chat.id)) >= MAX_MESSAGES:
        raise HTTPException(409, "This conversation is full. Start a new one.")
    question = body.content.strip()
    plan = guard(question)
    # Always attempt retrieval — even for Urdu queries (engine translates terms before searching)
    passages = [] if plan.refuse else retrieve(db, question)
    text = plan.refuse
    ai = False
    if not text and plan.safety:  # emergencies and self-harm get the fixed, reviewed wording: the model is never involved
        text = compose(question, plan, passages)
    if not text:
        try:
            ans = get_provider().answer(question, passages, body.language)
            text = ((plan.safety + "\n\n") if plan.safety else "") + ans.text
            ai = True
        except AINotEnabled:
            text = compose(question, plan, passages)
    sources = [{"kind": "section", "id": p.section_id, "label": p.label, "title": p.title} for p in passages[:4]]
    suggestions = list(plan.suggestions)
    if plan.urdu:
        suggestions.append({"kind": "guide", "label": "Urdu guides and glossary", "link": "/app/rights"})
    if plan.advice_note or plan.safety or plan.refuse:
        suggestions.append({"kind": "lawyer", "label": "Find a lawyer", "link": "/app/lawyers"})
    db.add(ChatMessage(chat_id=chat.id, role="user", content=question))
    reply = ChatMessage(chat_id=chat.id, role="assistant", content=text, citations=sources + suggestions)
    db.add(reply)
    if chat.title == "New conversation":
        chat.title = re.sub(r"\s+", " ", question)[:60]
    chat.updated_at = func.now()
    db.commit()
    out = msg_out(reply)

    def stream():
        yield sse("meta", {"sources": out["sources"], "suggestions": out["suggestions"], "ai": ai})
        for chunk in re.findall(r"\S+\s*|\s+", text):  # word-by-word so the screen fills as a person would read it
            yield sse("token", chunk)
            time.sleep(0.008)
        yield sse("done", {"id": out["id"]})

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


class Rate(BaseModel):
    rating: int = Field(ge=-1, le=1)


def _message(db: Session, user: User, mid: uuid.UUID) -> ChatMessage:
    m = db.scalar(select(ChatMessage).join(Chat, Chat.id == ChatMessage.chat_id).where(ChatMessage.id == mid, Chat.user_id == user.id, ChatMessage.role == "assistant"))
    if not m:
        raise HTTPException(404, "We couldn't find that answer.")
    return m


@router.post("/messages/{mid}/rating")
def rate(mid: uuid.UUID, body: Rate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    m = _message(db, user, mid)
    m.rating = body.rating or None
    db.commit()
    return {"rating": m.rating}


@router.post("/messages/{mid}/flag")
def flag(mid: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    m = _message(db, user, mid)
    m.flagged = True
    db.commit()
    return {"flagged": True}
