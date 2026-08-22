"""
ChatSession Model

Represents a single conversation thread between a user and the AI assistant.
Stores metadata (symptom tags, triage flags) in a JSONB column for flexibility.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class ChatSession(db.Model):
    """A conversation session container."""

    __tablename__ = "chat_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(
        String(200), default="New Conversation", nullable=False
    )
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    session_metadata: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, default=dict
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    user = relationship("User", back_populates="sessions")
    messages = relationship(
        "ChatMessage",
        back_populates="session",
        lazy="dynamic",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at.asc()",
    )

    def get_recent_messages(self, limit: int = 3) -> list:
        """
        Retrieve the most recent conversation turns.
        Indexed query targeting <10ms response time.
        """
        from app.models.message import ChatMessage

        return (
            ChatMessage.query.filter_by(session_id=self.id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit)
            .all()[::-1]  # Reverse to chronological order
        )

    def to_dict(self, include_messages: bool = False) -> dict:
        """Serialize session to dictionary."""
        data = {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "title": self.title,
            "summary": self.summary,
            "metadata": self.session_metadata,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        if include_messages:
            data["messages"] = [msg.to_dict() for msg in self.messages.all()]
        return data

    def __repr__(self) -> str:
        return f"<ChatSession {self.id} user={self.user_id}>"
