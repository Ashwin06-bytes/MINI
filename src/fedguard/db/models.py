"""Dialect-portable SQLAlchemy 2.0 ORM models for FEDGUARD AI.

Privacy invariant: NO raw transactions table exists. Only privacy-preserving
aggregate metrics, model artifacts, fraud prediction outputs, and hash-chained
audit logs are persisted.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class Base(DeclarativeBase):
    """Declarative base for all FEDGUARD ORM models."""


class Institution(Base):
    """Participating financial institution."""

    __tablename__ = "institutions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    region: Mapped[str] = mapped_column(String(64), nullable=False, default="US-East")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    bank_clients: Mapped[list[BankClient]] = relationship(
        back_populates="institution", cascade="all, delete-orphan"
    )
    users: Mapped[list[User]] = relationship(back_populates="institution")


class BankClient(Base):
    """Federated bank node participating in training rounds."""

    __tablename__ = "bank_clients"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    institution_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False
    )
    client_key: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    region: Mapped[str] = mapped_column(String(64), nullable=False, default="US-East")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="online")
    samples_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    local_auc_pr: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    drift_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    public_key_pem: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_sync: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    institution: Mapped[Institution] = relationship(back_populates="bank_clients")
    privacy_budgets: Mapped[list[PrivacyBudget]] = relationship(
        back_populates="bank_client", cascade="all, delete-orphan"
    )
    aggregation_events: Mapped[list[AggregationEvent]] = relationship(
        back_populates="bank_client", cascade="all, delete-orphan"
    )
    aura_decisions: Mapped[list[AuraDecision]] = relationship(
        back_populates="bank_client", cascade="all, delete-orphan"
    )


class User(Base):
    """Platform user with RBAC role."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="bank_analyst")
    institution_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("institutions.id", ondelete="SET NULL"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    institution: Mapped[Institution | None] = relationship(back_populates="users")


class TrainingRound(Base):
    """Federated training round summary and metrics."""

    __tablename__ = "training_rounds"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    round_number: Mapped[int] = mapped_column(Integer, unique=True, index=True, nullable=False)
    strategy: Mapped[str] = mapped_column(String(64), nullable=False, default="AURA-Adaptive")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    global_auc_pr: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    global_f1: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    loss: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    aura_weight_variance: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    epsilon_cumulative: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    aggregation_events: Mapped[list[AggregationEvent]] = relationship(
        back_populates="training_round", cascade="all, delete-orphan"
    )
    aura_decisions: Mapped[list[AuraDecision]] = relationship(
        back_populates="training_round", cascade="all, delete-orphan"
    )


class ModelVersion(Base):
    """Registered global model artifact metadata."""

    __tablename__ = "model_versions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    version: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    round_number: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    auc_pr: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    f1_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    stage: Mapped[str] = mapped_column(String(32), nullable=False, default="staging")
    sha256_prefix: Mapped[str] = mapped_column(String(32), nullable=False)
    artifact_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PrivacyBudget(Base):
    """Per-bank differential privacy accountant state."""

    __tablename__ = "privacy_budgets"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    bank_client_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("bank_clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    mechanism: Mapped[str] = mapped_column(String(64), nullable=False, default="Gaussian-RDP")
    epsilon_spent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    epsilon_budget: Mapped[float] = mapped_column(Float, nullable=False, default=8.0)
    delta: Mapped[float] = mapped_column(Float, nullable=False, default=1e-5)
    noise_multiplier: Mapped[float] = mapped_column(Float, nullable=False, default=1.1)
    clipping_norm: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    bank_client: Mapped[BankClient] = relationship(back_populates="privacy_budgets")


class AggregationEvent(Base):
    """Per-client aggregation record within a training round."""

    __tablename__ = "aggregation_events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    round_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("training_rounds.id", ondelete="CASCADE"), nullable=False, index=True
    )
    bank_client_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("bank_clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    accepted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    staleness: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    training_round: Mapped[TrainingRound] = relationship(back_populates="aggregation_events")
    bank_client: Mapped[BankClient] = relationship(back_populates="aggregation_events")


class AuraDecision(Base):
    """AURA adaptive defense decision per client per round."""

    __tablename__ = "aura_decisions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    round_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("training_rounds.id", ondelete="CASCADE"), nullable=False, index=True
    )
    bank_client_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("bank_clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    cosine_anomaly_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    drift_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    weight_assigned: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    resolved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    training_round: Mapped[TrainingRound] = relationship(back_populates="aura_decisions")
    bank_client: Mapped[BankClient] = relationship(back_populates="aura_decisions")


class Alert(Base):
    """Operational and security alerts surfaced to the command console."""

    __tablename__ = "alerts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, default="medium")
    source_bank: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    acknowledged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    acknowledged_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FraudPrediction(Base):
    """Fraud inference output and attribution summary (zero raw transaction rows)."""

    __tablename__ = "fraud_predictions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    transaction_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    fraud_probability: Mapped[float] = mapped_column(Float, nullable=False)
    risk_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    attributions_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ExperimentResult(Base):
    """Benchmark and ablation experiment run record."""

    __tablename__ = "experiment_results"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    run_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    strategy: Mapped[str] = mapped_column(String(64), nullable=False)
    dp_epsilon: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    auc_pr: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    f1_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    byzantine_resilience: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    """Tamper-evident SHA-256 hash-chained governance audit log."""

    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    seq: Mapped[int] = mapped_column(Integer, unique=True, index=True, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    actor: Mapped[str] = mapped_column(String(128), nullable=False)
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    resource: Mapped[str] = mapped_column(String(160), nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False, default="success")
    ip_address: Mapped[str] = mapped_column(String(64), nullable=False, default="127.0.0.1")
    details_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(64), nullable=False)
