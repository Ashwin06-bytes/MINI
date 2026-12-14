"""Tests for time-aware splitting and five-bank partition utilities."""

from __future__ import annotations

import numpy as np

from fedguard.datasets.scenarios import apply_feature_shift, apply_label_flip
from fedguard.datasets.splitting import (
    chronological_split,
    dirichlet_partition,
    validate_no_overlap,
)
from fedguard.datasets.ulb_adapter import ULBAdapter


def test_chronological_split_is_non_overlapping_and_ordered() -> None:
    bundle = ULBAdapter().load(synthetic_if_missing=True, n_samples=1000, seed=7)
    split = chronological_split(bundle)

    assert split.overlap_count() == 0
    validate_no_overlap(split.train_indices, split.validation_indices, split.test_indices)
    assert max(bundle.timestamps[split.train_indices]) <= min(
        bundle.timestamps[split.validation_indices]
    )
    assert max(bundle.timestamps[split.validation_indices]) <= min(
        bundle.timestamps[split.test_indices]
    )


def test_dirichlet_partition_is_deterministic_and_covers_every_row() -> None:
    bundle = ULBAdapter().load(synthetic_if_missing=True, n_samples=1000, seed=7)
    split = chronological_split(bundle)
    first = dirichlet_partition(bundle, indices=split.train_indices, alpha=0.3, seed=11)
    second = dirichlet_partition(bundle, indices=split.train_indices, alpha=0.3, seed=11)

    assert set(first) == {
        "bank_alpha",
        "bank_beta",
        "bank_gamma",
        "bank_delta",
        "bank_epsilon",
    }
    all_indices = np.concatenate([indices for indices in first.values()])
    assert len(np.unique(all_indices)) == len(split.train_indices)
    assert all(np.array_equal(first[key], second[key]) for key in first)


def test_scenario_injectors_do_not_change_labels_or_test_rows_unexpectedly() -> None:
    bundle = ULBAdapter().load(synthetic_if_missing=True, n_samples=200, seed=9)
    split = chronological_split(bundle)
    bank_indices = split.train_indices[:20]

    shifted = apply_feature_shift(
        bundle,
        bank_indices=bank_indices,
        feature_indices=(0, 1),
        shift=2.0,
    )
    assert np.array_equal(shifted.labels, bundle.labels)
    assert np.array_equal(shifted.features[split.test_indices], bundle.features[split.test_indices])

    flipped = apply_label_flip(bundle, bank_indices=bank_indices, fraction=0.5, seed=3)
    assert np.array_equal(flipped.features, bundle.features)
    assert np.array_equal(flipped.labels[split.test_indices], bundle.labels[split.test_indices])
