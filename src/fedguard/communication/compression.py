"""Top-K sparsification and residual error feedback with byte accounting."""

from __future__ import annotations

import numpy as np


def top_k_sparsify(
    tensor: np.ndarray,
    *,
    fraction: float,
    residual: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, int]:
    """Sparsify a tensor to its largest-magnitude entries."""
    if not 0.0 < fraction <= 1.0:
        raise ValueError("fraction must be in (0, 1]")
    values = np.asarray(tensor, dtype=np.float32).copy()
    if residual is not None:
        residual_arr = np.asarray(residual, dtype=np.float32)
        if residual_arr.shape != values.shape:
            raise ValueError("residual shape must match tensor")
        values += residual_arr
    flat = values.ravel()
    k = max(1, int(np.ceil(flat.size * fraction)))
    sparse = np.zeros_like(flat)
    if k >= flat.size:
        sparse[:] = flat
        residual_out = np.zeros_like(flat)
        byte_count = int(flat.nbytes)
        return sparse.reshape(values.shape), residual_out.reshape(values.shape), byte_count
    indices = np.argpartition(np.abs(flat), -k)[-k:]
    sparse[indices] = flat[indices]
    residual_out = flat - sparse
    byte_count = int(indices.nbytes + sparse[indices].nbytes)
    return sparse.reshape(values.shape), residual_out.reshape(values.shape), byte_count


def reconstruct(
    sparse_updates: list[np.ndarray],
) -> np.ndarray:
    """Reconstruct the sum of sparse model update tensors."""
    if not sparse_updates:
        raise ValueError("at least one sparse update is required")
    shape = np.asarray(sparse_updates[0]).shape
    if any(np.asarray(update).shape != shape for update in sparse_updates):
        raise ValueError("all sparse updates must have identical shapes")
    return np.sum([np.asarray(update, dtype=np.float32) for update in sparse_updates], axis=0)
