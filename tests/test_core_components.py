"""Core component tests for aggregation, AURA, privacy and communication."""

from __future__ import annotations

import numpy as np

from fedguard.aura.orchestrator import AuraOrchestrator
from fedguard.aura.schemas import AuraConfig, ClientUpdate
from fedguard.communication.compression import reconstruct, top_k_sparsify
from fedguard.federated.aggregation import (
    coordinate_median,
    fedavg,
    guarded_multi_krum,
)
from fedguard.privacy.dp_accountant import RdpAccountant
from fedguard.privacy.secagg import aggregate_masked_vectors


def test_fedavg_and_coordinate_median() -> None:
    updates = [
        [np.array([1.0, 2.0]), np.array([3.0])],
        [np.array([3.0, 4.0]), np.array([5.0])],
    ]
    average = fedavg(updates, [1, 3])
    median = coordinate_median(updates)
    assert np.allclose(average[0], [2.5, 3.5])
    assert np.allclose(median[0], [2.0, 3.0])


def test_krum_guard_returns_none_below_required_quorum() -> None:
    updates = [[np.array([1.0])], [np.array([2.0])], [np.array([3.0])]]
    assert guarded_multi_krum(updates, f=1) is None


def test_aura_reaches_accept_reject_and_quarantine_states() -> None:
    config = AuraConfig(theta_anom=0.65, hard_reject_margin=0.15)
    orchestrator = AuraOrchestrator(config)
    updates = [
        ClientUpdate(
            client_id="normal",
            round_id=1,
            base_round=1,
            num_samples=10,
            weights=[np.array([1.0])],
            metrics={"anomaly_score": 0.1, "drift_score": 0.1},
        ),
        ClientUpdate(
            client_id="quarantine",
            round_id=1,
            base_round=1,
            num_samples=10,
            weights=[np.array([2.0])],
            metrics={"anomaly_score": 0.70, "drift_score": 0.1},
        ),
        ClientUpdate(
            client_id="reject",
            round_id=1,
            base_round=1,
            num_samples=10,
            weights=[np.array([100.0])],
            metrics={"anomaly_score": 0.90, "drift_score": 0.1},
        ),
    ]
    result = orchestrator.process_round(1, updates)
    states = {decision.client_id: decision.state.value for decision in result.decisions}
    assert states["normal"] == "ACCEPTED"
    assert states["quarantine"] == "QUARANTINED"
    assert states["reject"] == "REJECTED"


def test_rdp_budget_is_monotonic_and_blocked() -> None:
    accountant = RdpAccountant(
        noise_multiplier=1.0,
        delta=1e-5,
        epsilon_limit=1.0,
    )
    assert accountant.get_epsilon() == 0.0
    accountant.add_step()
    assert accountant.get_epsilon() > 0.0
    assert accountant.can_participate() is False


def test_top_k_residual_and_reconstruction() -> None:
    sparse_a, residual_a, byte_count = top_k_sparsify(
        np.array([1.0, 4.0, 2.0]),
        fraction=0.34,
    )
    sparse_b, residual_b, _ = top_k_sparsify(
        np.array([2.0, 1.0, 5.0]),
        fraction=0.34,
    )
    assert byte_count > 0
    assert np.any(residual_a != 0.0)
    assert np.allclose(reconstruct([sparse_a, sparse_b]), np.array([2.0, 4.0, 7.0]))


def test_masked_vectors_preserve_aggregate_sum() -> None:
    result = aggregate_masked_vectors(
        [np.array([1.0, 2.0]), np.array([3.0, 4.0])]
    )
    assert np.allclose(result, np.array([4.0, 6.0]))
