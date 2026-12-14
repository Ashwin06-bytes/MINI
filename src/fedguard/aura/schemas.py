"""Pydantic schemas and configuration for the AURA defense & adaptation engine."""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ClientState(StrEnum):
    """Five-state classification for federated bank updates."""

    ACCEPTED = "ACCEPTED"
    WEIGHTED = "WEIGHTED"
    DELAYED = "DELAYED"
    QUARANTINED = "QUARANTINED"
    REJECTED = "REJECTED"


class AggregationMethod(StrEnum):
    """Supported robust aggregation algorithms."""

    FEDAVG = "fedavg"
    MULTI_KRUM = "multi_krum"
    COORDINATE_MEDIAN = "coordinate_median"
    TRIMMED_MEAN = "trimmed_mean"


class AuraConfig(BaseModel):
    """Configuration for AURA centered on 3 primary knobs + fairness floor.

    Primary knobs:
        alpha_stale: Exponential staleness decay rate (>= 0.0).
        theta_anom: Anomaly score threshold in (0.0, 1.0] for quarantine/rejection.
        gamma_drift: Drift adaptation sensitivity in [0.0, 1.0] used to forgive
            coherent natural drift in the drift-vs-poisoning discriminator.
        omega_min: Fairness weight floor in [0.0, 1.0] ensuring honest minority
            or non-IID banks retain minimum representation.
    """

    model_config = ConfigDict(extra="ignore")

    # 3 primary knobs + fairness floor
    alpha_stale: float = Field(default=0.25, ge=0.0)
    theta_anom: float = Field(default=0.65, gt=0.0, le=1.0)
    gamma_drift: float = Field(default=0.50, ge=0.0, le=1.0)
    omega_min: float = Field(default=0.10, ge=0.0, le=1.0)

    # Staleness & quarantine bounds
    max_staleness_rounds: int = Field(default=5, ge=0)
    quarantine_release_rounds: int = Field(default=3, ge=1)
    hard_reject_margin: float = Field(default=0.15, ge=0.0, le=0.5)

    # Norm clipping & EMA
    norm_clip_quantile: float = Field(default=0.75, gt=0.0, le=1.0)
    norm_clip_multiplier: float = Field(default=2.0, ge=1.0)
    min_norm_clip: float = Field(default=1.0, gt=0.0)
    ema_decay: float = Field(default=0.80, ge=0.0, lt=1.0)

    # Drift detection
    adwin_delta: float = Field(default=0.002, gt=0.0, lt=1.0)
    page_hinkley_delta: float = Field(default=0.005, gt=0.0)
    page_hinkley_threshold: float = Field(default=50.0, gt=0.0)
    psi_threshold: float = Field(default=0.25, gt=0.0)

    # Aggregation & validation
    default_aggregator: AggregationMethod = Field(default=AggregationMethod.MULTI_KRUM)
    krum_f: int = Field(default=1, ge=0)
    trimmed_mean_beta: float = Field(default=0.20, ge=0.0, lt=0.5)
    rollback_tolerance: float = Field(default=0.02, ge=0.0)
    sandbox_proxy_enabled: bool = Field(default=False)

    @classmethod
    def from_yaml(cls, path: Path | str) -> AuraConfig:
        """Load AuraConfig from a YAML file (reading top-level or `aura` section)."""
        target = Path(path)
        if not target.exists():
            raise FileNotFoundError(f"AURA config file not found: {target}")
        with target.open("r", encoding="utf-8") as handle:
            raw: dict[str, Any] = yaml.safe_load(handle) or {}
        section = raw.get("aura", raw)
        return cls.model_validate(section)


class ClientUpdate(BaseModel):
    """Incoming model update from a federated bank node."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    client_id: str = Field(min_length=1)
    round_id: int = Field(ge=0)
    base_round: int = Field(ge=0)
    num_samples: int = Field(ge=1)
    weights: list[np.ndarray]
    metrics: dict[str, float] = Field(default_factory=dict)
    feature_stats: dict[str, list[float]] | None = None

    @field_validator("weights")
    @classmethod
    def _validate_weights(cls, value: list[np.ndarray]) -> list[np.ndarray]:
        if not value:
            raise ValueError("weights must contain at least one ndarray")
        return [np.asarray(arr, dtype=np.float32) for arr in value]


class ClientDecision(BaseModel):
    """Per-client AURA classification and weighting decision for a round."""

    client_id: str
    round_id: int
    state: ClientState
    weight: float = Field(ge=0.0)
    staleness: int = Field(ge=0)
    staleness_factor: float = Field(ge=0.0, le=1.0)
    anomaly_score: float = Field(ge=0.0, le=1.0)
    cosine_similarity: float = Field(ge=-1.0, le=1.0)
    norm: float = Field(ge=0.0)
    drift_score: float = Field(ge=0.0, le=1.0)
    is_natural_drift: bool = False
    reason: str = ""


class DriftReport(BaseModel):
    """Output from the multi-signal drift monitor (ADWIN + PageHinkley + PSI)."""

    round_id: int
    adwin_detected: bool = False
    page_hinkley_detected: bool = False
    psi_score: float = Field(default=0.0, ge=0.0)
    psi_detected: bool = False
    combined_drift_score: float = Field(default=0.0, ge=0.0, le=1.0)
    drift_type: str = "none"


class DiscriminatorResult(BaseModel):
    """Output from the drift-vs-poisoning discriminator."""

    client_id: str
    classification: str  # "normal" | "natural_drift" | "poisoning" | "ambiguous"
    confidence: float = Field(ge=0.0, le=1.0)
    drift_evidence: float = Field(ge=0.0, le=1.0)
    poison_evidence: float = Field(ge=0.0, le=1.0)
    reason: str = ""


class ValidationResult(BaseModel):
    """Output from the Federated Median Validation Rollback gate."""

    round_id: int
    accepted: bool
    rolled_back: bool
    candidate_score: float
    baseline_score: float
    delta: float
    sandbox_used: bool = False
    reason: str = ""


class RoundResult(BaseModel):
    """Complete output of an AURA orchestration round."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    round_id: int
    aggregated_weights: list[np.ndarray] | None = None
    aggregator_used: AggregationMethod
    decisions: list[ClientDecision]
    drift_report: DriftReport
    validation: ValidationResult | None = None
    quarantined_clients: list[str] = Field(default_factory=list)
    active_clients: list[str] = Field(default_factory=list)
