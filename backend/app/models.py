"""Database schema for all ten modules.

Conventions (Postgres best practices):
- uuid primary keys (gen_random_uuid), timestamptz everywhere, text over varchar.
- Every foreign key is indexed. Hot filters use composite / partial indexes.
- Constraints live in the database (CHECK, UNIQUE) so bugs in app code fail closed.
"""
import uuid
from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Computed,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

PK = dict(primary_key=True, server_default=text("gen_random_uuid()"))
NOW = text("now()")


def uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), **PK)


def fk(target: str, *, nullable: bool = False, ondelete: str = "CASCADE") -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), ForeignKey(target, ondelete=ondelete), nullable=nullable, index=True)


def created() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=NOW, nullable=False)


# --------------------------------------------------------------------------- Module 1
class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role in ('citizen','lawyer','admin')", name="ck_users_role"),
        CheckConstraint("language in ('en','ur')", name="ck_users_language"),
        Index("uq_users_email_lower", text("lower(email)"), unique=True),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    email: Mapped[str] = mapped_column(Text, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    phone: Mapped[str | None] = mapped_column(Text)
    role: Mapped[str] = mapped_column(Text, nullable=False, server_default="citizen")
    language: Mapped[str] = mapped_column(Text, nullable=False, server_default="en")
    default_category: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    email_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    failed_logins: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created()


class EmailToken(Base):
    """Single-use verification / password reset tokens. Only the SHA-256 hash is stored."""

    __tablename__ = "email_tokens"
    __table_args__ = (CheckConstraint("kind in ('verify','reset')", name="ck_email_tokens_kind"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = fk("users.id")
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    token_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created()


class RefreshToken(Base):
    """Rotating refresh tokens. `family_id` lets us revoke the whole chain on reuse detection."""

    __tablename__ = "refresh_tokens"
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = fk("users.id")
    family_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created()


# --------------------------------------------------------------------------- Module 3 / 9
LAW_CATEGORIES = (
    "('constitutional','criminal','civil','family','property','labour','cyber','consumer','commercial',"
    "'evidence','tax','corporate','immigration','intellectual')"
)


class Act(Base):
    __tablename__ = "acts"
    __table_args__ = (CheckConstraint(f"category in {LAW_CATEGORIES}", name="ck_acts_category"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    short_name: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    year: Mapped[int | None] = mapped_column(Integer)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    created_at: Mapped[datetime] = created()
    sections: Mapped[list["Section"]] = relationship(back_populates="act", cascade="all, delete-orphan")


class Section(Base):
    __tablename__ = "sections"
    __table_args__ = (
        UniqueConstraint("act_id", "section_no", name="uq_sections_act_no"),
        Index("ix_sections_search", "search", postgresql_using="gin"),
        Index("ix_sections_act_order", "act_id", "position"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    act_id: Mapped[uuid.UUID] = fk("acts.id")
    chapter: Mapped[str | None] = mapped_column(Text)
    section_no: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    title: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    # Generated column: weighted full-text index over title (A) and body (B).
    search: Mapped[str] = mapped_column(
        TSVECTOR,
        Computed(
            "setweight(to_tsvector('english', coalesce(title,'')), 'A') || "
            "setweight(to_tsvector('english', coalesce(body,'')), 'B')",
            persisted=True,
        ),
    )
    act: Mapped[Act] = relationship(back_populates="sections")


class Bookmark(Base):
    __tablename__ = "bookmarks"
    __table_args__ = (UniqueConstraint("user_id", "section_id", name="uq_bookmarks_user_section"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = fk("users.id")
    section_id: Mapped[uuid.UUID] = fk("sections.id")
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created()


# --------------------------------------------------------------------------- Module 2 (AI stub)
class Chat(Base):
    __tablename__ = "chats"
    __table_args__ = (Index("ix_chats_user_updated", "user_id", "updated_at"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = fk("users.id")
    title: Mapped[str] = mapped_column(Text, nullable=False, server_default="New conversation")
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW, nullable=False)


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        CheckConstraint("role in ('user','assistant')", name="ck_chat_messages_role"),
        Index("ix_chat_messages_chat_created", "chat_id", "created_at"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    chat_id: Mapped[uuid.UUID] = fk("chats.id")
    role: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    citations: Mapped[list | None] = mapped_column(JSONB)
    rating: Mapped[int | None] = mapped_column(Integer)  # -1 / 1
    flagged: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    review_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created()


# --------------------------------------------------------------------------- Module 4
class UserDocument(Base):
    __tablename__ = "user_documents"
    __table_args__ = (
        CheckConstraint("source in ('generated','analysed')", name="ck_user_documents_source"),
        Index("ix_user_documents_user_created", "user_id", "created_at"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = fk("users.id")
    source: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    data: Mapped[dict | None] = mapped_column(JSONB)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    analysis: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = created()


# --------------------------------------------------------------------------- Module 5
class LawyerProfile(Base):
    __tablename__ = "lawyer_profiles"
    __table_args__ = (
        CheckConstraint("status in ('pending','approved','rejected')", name="ck_lawyer_status"),
        Index("ix_lawyer_browse", "city", "status"),
        Index("ix_lawyer_areas", "practice_areas", postgresql_using="gin"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    bar_council_no: Mapped[str] = mapped_column(Text, nullable=False)
    bar_council: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(Text, nullable=False)
    practice_areas: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, server_default=text("'{}'"))
    languages: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, server_default=text("'{}'"))
    experience_years: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    bio: Mapped[str | None] = mapped_column(Text)
    fee_note: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="pending")
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    rating_avg: Mapped[float] = mapped_column(Numeric(3, 2), nullable=False, server_default=text("0"))
    rating_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    created_at: Mapped[datetime] = created()


class AvailabilitySlot(Base):
    __tablename__ = "availability_slots"
    __table_args__ = (
        UniqueConstraint("lawyer_id", "starts_at", name="uq_slot_lawyer_start"),
        CheckConstraint("ends_at > starts_at", name="ck_slot_range"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    lawyer_id: Mapped[uuid.UUID] = fk("users.id")
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint("status in ('pending','confirmed','completed','cancelled','declined')", name="ck_appt_status"),
        # A slot can have at most one live appointment: this is what prevents double booking.
        Index(
            "uq_appt_slot_live",
            "slot_id",
            unique=True,
            postgresql_where=text("status in ('pending','confirmed')"),
        ),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    slot_id: Mapped[uuid.UUID] = fk("availability_slots.id")
    citizen_id: Mapped[uuid.UUID] = fk("users.id")
    lawyer_id: Mapped[uuid.UUID] = fk("users.id")
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="pending")
    issue_summary: Mapped[str | None] = mapped_column(Text)
    lawyer_note: Mapped[str | None] = mapped_column(Text)
    # Sections the citizen chose to share ahead of the consultation: [{id, label, title}]
    shared_sections: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    created_at: Mapped[datetime] = created()


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (CheckConstraint("rating between 1 and 5", name="ck_review_rating"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    appointment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("appointments.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    citizen_id: Mapped[uuid.UUID] = fk("users.id")
    lawyer_id: Mapped[uuid.UUID] = fk("users.id")
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created()


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_unread", "user_id", "created_at", postgresql_where=text("read_at is null")),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = fk("users.id")
    title: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str | None] = mapped_column(Text)
    link: Mapped[str | None] = mapped_column(Text)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created()


# --------------------------------------------------------------------------- Module 6
class Case(Base):
    __tablename__ = "cases"
    __table_args__ = (
        CheckConstraint("status in ('open','stayed','decided','closed')", name="ck_case_status"),
        Index("ix_cases_user_status", "user_id", "status"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = fk("users.id")
    title: Mapped[str] = mapped_column(Text, nullable=False)
    court: Mapped[str] = mapped_column(Text, nullable=False)
    case_no: Mapped[str] = mapped_column(Text, nullable=False)
    case_type: Mapped[str] = mapped_column(Text, nullable=False)
    parties: Mapped[str | None] = mapped_column(Text)
    lawyer_id: Mapped[uuid.UUID | None] = fk("users.id", nullable=True, ondelete="SET NULL")
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="open")
    created_at: Mapped[datetime] = created()


class Hearing(Base):
    __tablename__ = "hearings"
    __table_args__ = (
        # Reminder scheduler scans only hearings that are still waiting for a reminder.
        Index("ix_hearings_due", "hearing_date", postgresql_where=text("reminded_at is null")),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    case_id: Mapped[uuid.UUID] = fk("cases.id")
    hearing_date: Mapped[date] = mapped_column(Date, nullable=False)
    purpose: Mapped[str | None] = mapped_column(Text)
    outcome: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    reminded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created()


class CaseFile(Base):
    __tablename__ = "case_files"
    id: Mapped[uuid.UUID] = uuid_pk()
    case_id: Mapped[uuid.UUID] = fk("cases.id")
    hearing_id: Mapped[uuid.UUID | None] = fk("hearings.id", nullable=True, ondelete="SET NULL")
    original_name: Mapped[str] = mapped_column(Text, nullable=False)
    stored_name: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    content_type: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = created()


class CaseShare(Base):
    __tablename__ = "case_shares"
    __table_args__ = (UniqueConstraint("case_id", "lawyer_id", name="uq_case_share"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    case_id: Mapped[uuid.UUID] = fk("cases.id")
    lawyer_id: Mapped[uuid.UUID] = fk("users.id")
    can_edit: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created()


# --------------------------------------------------------------------------- Module 7
class Judgment(Base):
    __tablename__ = "judgments"
    __table_args__ = (
        Index("ix_judgments_search", "search", postgresql_using="gin"),
        Index("ix_judgments_court_year", "court", "year"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    citation: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    court: Mapped[str] = mapped_column(Text, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    bench: Mapped[str | None] = mapped_column(Text)
    facts: Mapped[str | None] = mapped_column(Text)
    issue: Mapped[str | None] = mapped_column(Text)
    decision: Mapped[str | None] = mapped_column(Text)
    principle: Mapped[str | None] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    search: Mapped[str] = mapped_column(
        TSVECTOR,
        Computed(
            "setweight(to_tsvector('english', coalesce(title,'')), 'A') || "
            "setweight(to_tsvector('english', coalesce(principle,'') || ' ' || coalesce(issue,'')), 'B') || "
            "setweight(to_tsvector('english', coalesce(body,'')), 'C')",
            persisted=True,
        ),
    )
    created_at: Mapped[datetime] = created()


class JudgmentSection(Base):
    __tablename__ = "judgment_sections"
    judgment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("judgments.id", ondelete="CASCADE"), primary_key=True
    )
    section_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sections.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class ResearchFolder(Base):
    __tablename__ = "research_folders"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_folder_user_name"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = fk("users.id")
    name: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = created()


class FolderItem(Base):
    __tablename__ = "folder_items"
    __table_args__ = (UniqueConstraint("folder_id", "judgment_id", name="uq_folder_item"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    folder_id: Mapped[uuid.UUID] = fk("research_folders.id")
    judgment_id: Mapped[uuid.UUID] = fk("judgments.id")
    note: Mapped[str | None] = mapped_column(Text)
    highlight: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created()


# --------------------------------------------------------------------------- Module 8
class Complaint(Base):
    __tablename__ = "complaints"
    __table_args__ = (Index("ix_complaints_user_created", "user_id", "created_at"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = fk("users.id")
    category: Mapped[str] = mapped_column(Text, nullable=False)
    answers: Mapped[dict] = mapped_column(JSONB, nullable=False)
    forum: Mapped[str] = mapped_column(Text, nullable=False)
    needs_lawyer: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    draft: Mapped[str | None] = mapped_column(Text)
    steps: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    created_at: Mapped[datetime] = created()


# --------------------------------------------------------------------------- Module 9
class AuditLog(Base):
    __tablename__ = "audit_log"
    __table_args__ = (Index("ix_audit_created", "created_at"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    actor_id: Mapped[uuid.UUID | None] = fk("users.id", nullable=True, ondelete="SET NULL")
    action: Mapped[str] = mapped_column(Text, nullable=False)
    target: Mapped[str | None] = mapped_column(Text)
    details: Mapped[dict | None] = mapped_column(JSONB)
    ip: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created()


# --------------------------------------------------------------------------- Module 10
class GlossaryTerm(Base):
    __tablename__ = "glossary_terms"
    id: Mapped[uuid.UUID] = uuid_pk()
    term: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    term_ur: Mapped[str | None] = mapped_column(Text)
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    section_id: Mapped[uuid.UUID | None] = fk("sections.id", nullable=True, ondelete="SET NULL")


class RightsGuide(Base):
    __tablename__ = "rights_guides"
    __table_args__ = (UniqueConstraint("slug", "language", name="uq_guide_slug_lang"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    slug: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(Text, nullable=False, server_default="en")
    topic: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[list] = mapped_column(JSONB, nullable=False)  # list of {heading, text, section_refs}


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"
    __table_args__ = (CheckConstraint("correct_index between 0 and 3", name="ck_quiz_correct"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    topic: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    correct_index: Mapped[int] = mapped_column(Integer, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    section_id: Mapped[uuid.UUID | None] = fk("sections.id", nullable=True, ondelete="SET NULL")


class Scenario(Base):
    __tablename__ = "scenarios"
    id: Mapped[uuid.UUID] = uuid_pk()
    topic: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    situation: Mapped[str] = mapped_column(Text, nullable=False)
    choices: Mapped[list] = mapped_column(JSONB, nullable=False)  # [{text, outcome, correct, section_ref}]


class UserProgress(Base):
    __tablename__ = "user_progress"
    __table_args__ = (
        CheckConstraint("kind in ('guide','quiz','scenario')", name="ck_progress_kind"),
        Index("ix_progress_user_topic", "user_id", "topic"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = fk("users.id")
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    topic: Mapped[str] = mapped_column(Text, nullable=False)
    ref: Mapped[str | None] = mapped_column(Text)
    score: Mapped[int | None] = mapped_column(Integer)
    max_score: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = created()
