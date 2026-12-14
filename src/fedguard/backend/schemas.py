"""Pydantic API schemas for the FEDGUARD dashboard and governance contracts."""

from __future__ import annotations

from pydantic import BaseModel, Field


class HealthStatus(BaseModel):
    status: str
    version: str
    active_round: int
    connected_banks: int
    privacy_budget_epsilon: float
    uptime_seconds: float


class RoundMetricPoint(BaseModel):
    round: int
    global_auc_pr: float
    global_f1: float
    loss: float
    aura_weight_variance: float
    epsilon_cumulative: float


class AlertSummary(BaseModel):
    id: str
    timestamp: str
    severity: str
    source_bank: str
    category: str
    message: str


class CommandOverviewData(BaseModel):
    global_auc_pr: float
    fraud_catch_rate: float
    false_positive_rate: float
    active_banks: int
    total_banks: int
    current_round: int
    epsilon_spent: float
    epsilon_limit: float
    round_metrics: list[RoundMetricPoint]
    recent_alerts: list[AlertSummary]


class BankNode(BaseModel):
    bank_id: str
    name: str
    region: str
    status: str
    samples_count: int
    local_auc_pr: float
    epsilon_spent: float
    epsilon_budget: float
    delta: float
    drift_score: float
    last_sync: str


class BankNetworkData(BaseModel):
    banks: list[BankNode]
    dp_mechanism: str
    noise_multiplier: float
    clipping_norm: float
    secure_aggregation: bool


class AuraParameters(BaseModel):
    strategy: str
    drift_threshold: float = Field(ge=0.0, le=1.0)
    reputation_decay: float = Field(ge=0.0)
    local_epochs: int = Field(ge=1)
    learning_rate: float = Field(gt=0.0)
    min_clients_per_round: int = Field(ge=1, le=5)


class TrainingConsoleData(BaseModel):
    status: str
    current_round: int
    total_rounds: int
    elapsed_seconds: float
    aura_params: AuraParameters
    round_history: list[RoundMetricPoint]
    last_updated: str


class FraudScoreRequest(BaseModel):
    transaction_id: str = Field(min_length=1)
    amount: float = Field(ge=0.0)
    merchant_category: str
    channel: str
    country_mismatch: bool
    velocity_1h: int = Field(ge=0)
    device_trust_score: float = Field(ge=0.0, le=1.0)


class ShapAttribution(BaseModel):
    feature: str
    contribution: float
    value: str


class FraudScoreResponse(BaseModel):
    transaction_id: str
    fraud_probability: float
    risk_tier: str
    decision: str
    model_version: str
    latency_ms: float
    attributions: list[ShapAttribution]
    timestamp: str
