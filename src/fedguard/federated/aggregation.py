"""Framework-neutral FedAvg and robust model aggregators."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def _same_shape(values: Sequence[list[np.ndarray]]) -> bool:
    if not values:
        return False
    shape = [np.asarray(weight).shape for weight in values[0]]
    return all(
        [np.asarray(weight).shape for weight in update] == shape
        for update in values
    )


def fedavg(
    updates: Sequence[list[np.ndarray]],
    sample_counts: Sequence[int],
    *,
    minimum_weight: float = 0.0,
) -> list[np.ndarray]:
    """Aggregate updates by normalized, capped sample counts."""
    if not updates:
        raise ValueError("at least one update is required")
    if len(updates) != len(sample_counts):
        raise ValueError("updates and sample_counts must have equal lengths")
    if not _same_shape(updates):
        raise ValueError("all updates must have identical parameter shapes")
    counts = np.asarray(sample_counts, dtype=np.float64)
    if np.any(counts < 0):
        raise ValueError("sample counts must be non-negative")
    if counts.sum() <= 0:
        raise ValueError("sample counts must sum to a positive value")
    if minimum_weight < 0.0:
        raise ValueError("minimum_weight must be non-negative")

    weights = counts / counts.sum()
    if minimum_weight > 0.0:
        weights = np.maximum(weights, minimum_weight)
        weights /= weights.sum()

    return [
        np.sum(
            [
                weight * np.asarray(updates[index][layer], dtype=np.float64)
                for index, weight in enumerate(weights)
            ],
            axis=0,
        )
        for layer in range(len(updates[0]))
    ]


def coordinate_median(updates: Sequence[list[np.ndarray]]) -> list[np.ndarray]:
    """Aggregate each parameter coordinate by its median."""
    if not updates or not _same_shape(updates):
        raise ValueError("updates must be non-empty and have identical shapes")
    return [
        np.median(
            [np.asarray(update[layer], dtype=np.float64) for update in updates],
            axis=0,
        )
        for layer in range(len(updates[0]))
    ]


def trimmed_mean(
    updates: Sequence[list[np.ndarray]],
    *,
    beta: float = 0.2,
) -> list[np.ndarray]:
    """Trim a symmetric fraction of extremes in every parameter coordinate."""
    if not updates or not _same_shape(updates):
        raise ValueError("updates must be non-empty and have identical shapes")
    if not 0.0 <= beta < 0.5:
        raise ValueError("beta must be in [0, 0.5)")
    trim = int(np.floor(beta * len(updates)))
    return [
        _trimmed_layer(
            [np.asarray(update[layer], dtype=np.float64) for update in updates],
            trim=trim,
        )
        for layer in range(len(updates[0]))
    ]


def _trimmed_layer(values: Sequence[np.ndarray], *, trim: int) -> np.ndarray:
    stacked = np.stack([np.asarray(value) for value in values], axis=0)
    if trim:
        stacked = np.sort(stacked, axis=0)[trim:-trim]
    return np.mean(stacked, axis=0)


def guarded_multi_krum(
    updates: Sequence[list[np.ndarray]],
    *,
    f: int = 1,
    m: int | None = None,
) -> list[np.ndarray] | None:
    """Run Multi-Krum only when n >= 2*f + 3; return None as a safe fallback."""
    n = len(updates)
    if n < 2 * f + 3:
        return None
    if not updates or not _same_shape(updates):
        raise ValueError("updates must be non-empty and have identical shapes")
    flat = np.concatenate(
        [np.concatenate([np.asarray(part).ravel() for part in update]) for update in updates]
    ).reshape(n, -1)
    squared_distances = np.sum((flat[:, None, :] - flat[None, :, :]) ** 2, axis=2)
    neighbor_count = n - f - 2
    if neighbor_count < 1:
        return None
    scores = np.sort(squared_distances, axis=1)[:, 1 : neighbor_count + 1].sum(axis=1)
    selected_count = m if m is not None else max(n - f, 1)
    selected_count = min(max(selected_count, 1), n)
    selected = np.argsort(scores)[:selected_count]
    return [
        np.mean(
            [np.asarray(updates[index][layer], dtype=np.float64) for index in selected],
            axis=0,
        )
        for layer in range(len(updates[0]))
    ]
