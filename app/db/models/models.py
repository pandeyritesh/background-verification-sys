"""SQLAlchemy ORM models for the background verification system."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.ext.compiler import compiles

from app.db.base import Base


@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(type_, compiler, **kw):
    return "JSON"



def utc_now() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


class VerificationRequest(Base):
    """Stores a candidate's verification request."""

    __tablename__ = "verification_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_name = Column(String(255), nullable=False)
    candidate_data = Column(JSONB, nullable=False, default=dict)
    status = Column(String(50), nullable=False, default="PENDING")
    data_hash = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    # Relationships
    executions = relationship("VerificationExecution", back_populates="request", lazy="selectin")
    feedbacks = relationship("VerificationFeedback", back_populates="request", lazy="selectin")
    reports = relationship("VerificationReport", back_populates="request", lazy="selectin")
    audit_logs = relationship("AuditLog", back_populates="request", lazy="selectin")


class VerificationExecution(Base):
    """Stores individual agent execution results per verification request."""

    __tablename__ = "verification_executions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    request_id = Column(UUID(as_uuid=True), ForeignKey("verification_requests.id"), nullable=False)
    agent_name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False)
    status = Column(String(50), nullable=False, default="PENDING")
    result_json = Column(JSONB, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    execution_version = Column(Integer, nullable=False, default=1)
    dependencies = Column(JSONB, nullable=True, default=list)

    # Relationships
    request = relationship("VerificationRequest", back_populates="executions")


class VerificationFeedback(Base):
    """Stores user feedback for a verification request."""

    __tablename__ = "verification_feedback"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    request_id = Column(UUID(as_uuid=True), ForeignKey("verification_requests.id"), nullable=False)
    feedback = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    # Relationships
    request = relationship("VerificationRequest", back_populates="feedbacks")


class VerificationReport(Base):
    """Stores generated verification reports."""

    __tablename__ = "verification_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    request_id = Column(UUID(as_uuid=True), ForeignKey("verification_requests.id"), nullable=False)
    report_json = Column(JSONB, nullable=False, default=dict)
    risk_score = Column(Integer, nullable=False, default=0)
    risk_level = Column(String(20), nullable=False, default="LOW")
    execution_version = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    # Relationships
    request = relationship("VerificationRequest", back_populates="reports")


class AuditLog(Base):
    """Stores audit trail entries for verification operations."""

    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    request_id = Column(UUID(as_uuid=True), ForeignKey("verification_requests.id"), nullable=False)
    action = Column(String(255), nullable=False)
    details = Column(JSONB, nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    # Relationships
    request = relationship("VerificationRequest", back_populates="audit_logs")
