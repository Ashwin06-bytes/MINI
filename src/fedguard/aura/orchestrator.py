"""Framework-neutral AURA update classification and aggregation orchestrator."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from fedguard.aura.schemas import (
    AggregationMethod,
    AuraConfig,
    ClientDecision,
    ClientState,
    ClientUpdate,
    DiscriminatorResult,
    DriftReport,
    RoundResult,
)
from fedguard.federated.aggregation import (
    coordinate_median,
    fedavg,
    guarded_multi_krum,
    trimmed_mean,
)


def discriminator(
    *,
    anomaly_score: float,
    drift_score: float,
    theta_anom: float,
    gamma_drift: float,
) -> DiscriminatorResult:
    """Separate coherent drift evidence from poisoning evidence."""
    anomaly_score = float(np.clip(anomaly_score, 0.0, 1.0))
    drift_score = float(np.clip(drift_score, 0.0, 1.0))
    natural_drift = drift_score >= theta_anom and anomaly_score < theta_anom
    poisoning = anomaly_score >= theta_anom and drift_score < theta_anom
    if natural_drift:
        confidence = max(drift_score - anomaly_score, 0.0) * gamma_drift
        return DiscriminatorResult(
            client_id="",
            classification="natural_drift",
            confidence=float(np.clip(confidence, 0.0, 1.0)),
            drift_evidence=drift_score,
            poison_evidence=anomaly_score,
            reason="coherent drift is bounded by gamma_drift",
        )
    if poisoning:
        confidence = float(np.clip(anomaly_score - drift_score, 0.0, 1.0))
        return DiscriminatorResult(
            client_id="",
            classification="poisoning",
            confidence=confidence,
            drift_evidence=drift_score,
            poison_evidence=anomaly_score,
            reason="anomaly evidence exceeds drift evidence",
        )
    return DiscriminatorResult(
        client_id="",
        classification="ambiguous",
        confidence=float(min(anomaly_score, drift_score)),
        drift_evidence=drift_score,
        poison_evidence=anomaly_score,
        reason="insufficient evidence for drift-versus-poisoning separation",
    )


class AuraOrchestrator:
    """Classify bank updates and aggregate all eligible candidates."""

    def __init__(self, config: AuraConfig | None = None) -> None:
        self.config = config or AuraConfig()
        self._quarantine: dict[str, int] = {}
        self._seen_nonces: set[str] = set()

    def process_round(
        self,
        round_id: int,
        updates: Sequence[ClientUpdate],
        *,
        drift_report: DriftReport | None = None,
    ) -> RoundResult:
        decisions: list[ClientDecision] = []
        eligible: list[ClientUpdate] = []

        for update in updates:
            age = max(round_id - update.base_round, 0)
            stale_factor = float(
                np.exp(-self.config.alpha_stale * age)
            )
            anomaly = update.metrics.get("anomaly_score", 0.0)
            drift = update.metrics.get("drift_score", 0.0)
            cosine = float(update.metrics.get("cosine_similarity", 1.0))
            norm = float(update.metrics.get("update_norm", 0.0))
            if age > self.config.max_staleness_rounds:
                state = ClientState.DELAYED
                weight = 0.0
                reason = "stale_base_model_version"
            elif anomaly >= self.config.theta_anom + self.config.hard_reject_margin:
                state = ClientState.REJECTED
                weight = 0.0
                reason = "hard_anomaly_rejection"
            elif anomaly >= self.config.theta_anom:
                state = ClientState.QUARANTINED
                weight = 0.0
                reason = "anomaly_requires_reevaluation"
                self._quarantine[update.client_id] = (
                    self._quarantine.get(update.client_id, 0) + 1
                )
            elif drift >= self.config.psi_threshold:
                state = ClientState.WEIGHTED
                weight = max(
                    self.config.omega_min,
                    stale_factor * (1.0 - drift * (1.0 - self.config.gamma_drift)),
                )
                reason = "bounded_natural_drift_weighting"
                eligible.append(update)
            else:
                state = ClientState.ACCEPTED
                weight = max(self.config.omega_min, stale_factor)
                reason = "normal_policy_acceptance"
                eligible.append(update)

            decisions.append(
                ClientDecision(
                    client_id=update.client_id,
                    round_id=round_id,
                    state=state,
                    weight=weight,
                    staleness=age,
                    staleness_factor=stale_factor,
                    anomaly_score=float(np.clip(anomaly, 0.0, 1.0)),
                    cosine_similarity=float(np.clip(cosine, -1.0, 1.0)),
                    norm=max(norm, 0.0),
                    drift_score=float(np.clip(drift, 0.0, 1.0)),
                    is_natural_drift=drift >= self.config.psi_threshold
                    and anomaly < self.config.theta_anom,
                    reason=reason,
                )
            )

        if not eligible:
            aggregated = None
            quarantined = [
                update.client_id
                for update in updates
                if update.client_id in self._quarantine
            ]
        else:
            updates_list = [update.weights for update in eligible]
            counts = [update.num_samples for update in eligible]
            weights = np.asarray(
                [
                    max(
                        self.config.omega_min,
                        next(
                            decision.weight
                            for decision in decisions
                            if decision.client_id == update.client_id
                        ),
                    )
                    for update in eligible
                ],
                dtype=np.float64,
            )
            weights /= weights.sum()

            if self.config.default_aggregator == AggregationMethod.COORDINATE_MEDIAN:
                aggregated = coordinate_median(updates_list)
            elif self.config.default_aggregator == AggregationMethod.TRIMMED_MEAN:
                aggregated = trimmed_mean(
                    updates_list,
                    beta=self.config.trimmed_mean_beta,
                )
            elif self.config.default_aggregator == AggregationMethod.MULTI_KRUM:
                krum = guarded_multi_krum(
                    updates_list,
                    f=self.config.krum_f,
                )
                aggregated = krum if krum is not None else fedavg(updates_list, counts)
            else:
                aggregated = [
                    np.sum(
                        [
                            weight * np.asarray(update[layer], dtype=np.float64)
                            for weight, update in zip(weights, updates_list, strict=True)
                        ],
                        axis=0,
                    )
                    for layer in range(len(updates_list[0]))
                ]
            quarantined = [
                decision.client_id
                for decision in decisions
                if decision.state == ClientState.QUARANTINED
            ]

        report = drift_report or DriftReport(round_id=round_id)
        return RoundResult(
            round_id=round_id,
            aggregated_weights=aggregated,
            aggregator_used=self.config.default_aggregator,
            decisions=decisions,
            drift_report=report,
            quarantined_clients=quarantined,
            active_clients=[update.client_id for update in eligible],
        )
