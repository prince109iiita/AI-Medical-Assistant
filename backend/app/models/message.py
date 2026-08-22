"""
ChatMessage Model

Individual conversation turn with metadata for quality evaluation.
Composite index on (session_id, created_at) ensures <10ms retrieval
for the "last 3 turns" query pattern.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text, Float, Integer, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class ChatMessage(db.Model):
    """A single message in a conversation session."""

    __tablename__ = "chat_messages"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(
        String(20), nullable=False  # 'user', 'assistant', 'system'
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    audio_transcript: Mapped[str | None] = mapped_column(
        Text, nullable=True  # Raw AssemblyAI output before sanitization
    )
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latency_ms: Mapped[float | None] = mapped_column(
        Float, nullable=True  # Time to First Token measurement
    )
    is_emergency: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    is_partial: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False  # True if transcript was cut by disconnect
    )
    message_metadata: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, default=dict
        # Stores: tokens_input, tokens_output, policy_violations, confidence
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    session = relationship("ChatSession", back_populates="messages")

    # Composite index for fast "last N turns" retrieval
    __table_args__ = (
        Index(
            "ix_chat_messages_session_created",
            "session_id",
            "created_at",
            postgresql_using="btree",
        ),
    )

    def to_dict(self) -> dict:
        """Serialize message to dictionary."""
        return {
            "id": str(self.id),
            "session_id": str(self.session_id),
            "role": self.role,
            "content": self.content,
            "audio_transcript": self.audio_transcript,
            "token_count": self.token_count,
            "latency_ms": self.latency_ms,
            "is_emergency": self.is_emergency,
            "is_partial": self.is_partial,
            "metadata": self.message_metadata,
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<ChatMessage {self.id} role={self.role} session={self.session_id}>"
