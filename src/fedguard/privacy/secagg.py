"""Educational pairwise-mask secure aggregation simulation."""

from __future__ import annotations

import hashlib
from collections.abc import Sequence

import numpy as np


def masked_vector(
    vector: np.ndarray,
    peers: Sequence[str],
    *,
    bank_id: str,
    seed: int,
) -> np.ndarray:
    """Add deterministic pairwise masks to a vector for simulation only."""
    out = np.asarray(vector, dtype=np.float64).copy()
    for peer in peers:
        if peer == bank_id:
            continue
        pair_seed = int(
            hashlib.sha256(
                f"{seed}:{min(bank_id, peer)}:{max(bank_id, peer)}".encode()
            ).hexdigest()[:8],
            16,
        )
        pair_rng = np.random.default_rng(pair_seed)
        mask = pair_rng.normal(size=out.shape)
        if pair_seed % 2:
            out -= mask
        else:
            out += mask
    return out


def aggregate_masked_vectors(
    vectors: Sequence[np.ndarray],
) -> np.ndarray:
    """Sum masked vectors, preserving the demonstrated aggregate invariant."""
    if not vectors:
        raise ValueError("at least one masked vector is required")
    shape = np.asarray(vectors[0]).shape
    if any(np.asarray(vector).shape != shape for vector in vectors):
        raise ValueError("all vectors must have identical shapes")
    return np.sum([np.asarray(vector, dtype=np.float64) for vector in vectors], axis=0)
