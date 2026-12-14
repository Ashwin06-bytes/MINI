"""Synthetic drift and poisoning scenario injectors for isolated bank data."""

from __future__ import annotations

import numpy as np

from fedguard.datasets.adapter import DatasetBundle


def apply_feature_shift(
    bundle: DatasetBundle,
    *,
    bank_indices: np.ndarray,
    feature_indices: tuple[int, ...],
    shift: float,
) -> DatasetBundle:
    """Apply an abrupt feature shift only to the selected bank indices."""
    features = bundle.features.copy()
    for feature_index in feature_indices:
        features[bank_indices, feature_index] += shift
    return DatasetBundle(
        features=features,
        labels=bundle.labels.copy(),
        timestamps=bundle.timestamps.copy(),
        feature_names=list(bundle.feature_names),
        dataset_name=bundle.dataset_name,
        metadata={**bundle.metadata, "scenario": "abrupt_feature_shift"},
    )


def apply_label_flip(
    bundle: DatasetBundle,
    *,
    bank_indices: np.ndarray,
    seed: int = 42,
    fraction: float = 1.0,
) -> DatasetBundle:
    """Invert a bounded fraction of labels for a synthetic compromised bank."""
    if not 0.0 < fraction <= 1.0:
        raise ValueError("fraction must be in (0, 1]")
    rng = np.random.default_rng(seed)
    indices = np.asarray(bank_indices, dtype=np.int64)
    count = max(1, int(len(indices) * fraction))
    selected = rng.choice(indices, size=count, replace=False)
    labels = bundle.labels.copy()
    labels[selected] = 1 - labels[selected]
    return DatasetBundle(
        features=bundle.features.copy(),
        labels=labels,
        timestamps=bundle.timestamps.copy(),
        feature_names=list(bundle.feature_names),
        dataset_name=bundle.dataset_name,
        metadata={**bundle.metadata, "scenario": "label_flip"},
    )
