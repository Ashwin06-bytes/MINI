"""Time-aware data splitting and five-bank heterogeneous partition helpers."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from fedguard.datasets.adapter import DatasetBundle

BANK_IDS = ("bank_alpha", "bank_beta", "bank_gamma", "bank_delta", "bank_epsilon")


@dataclass(frozen=True)
class ChronologicalSplit:
    """Three protected dataset partitions with their row indices."""

    train_indices: np.ndarray
    validation_indices: np.ndarray
    test_indices: np.ndarray

    def overlap_count(self) -> int:
        """Count row indices shared by more than one protected split."""
        sets = (
            set(self.train_indices.tolist()),
            set(self.validation_indices.tolist()),
            set(self.test_indices.tolist()),
        )
        return sum(
            len(sets[left] & sets[right])
            for left in range(len(sets))
            for right in range(left + 1, len(sets))
        )


def chronological_split(
    bundle: DatasetBundle,
    train_fraction: float = 0.70,
    validation_fraction: float = 0.15,
) -> ChronologicalSplit:
    """Split a chronological bundle into train, validation and test portions."""
    if not 0.0 < train_fraction < 1.0:
        raise ValueError("train_fraction must be between zero and one")
    if not 0.0 < validation_fraction < 1.0:
        raise ValueError("validation_fraction must be between zero and one")
    if train_fraction + validation_fraction >= 1.0:
        raise ValueError("train_fraction and validation_fraction must leave room for test")
    if bundle.num_samples < 3:
        raise ValueError("at least three samples are required")

    order = np.argsort(bundle.timestamps, kind="stable")
    n_train = int(np.floor(bundle.num_samples * train_fraction))
    n_validation = int(np.floor(bundle.num_samples * validation_fraction))
    train_stop = n_train
    validation_stop = n_train + n_validation
    result = ChronologicalSplit(
        train_indices=order[:train_stop].copy(),
        validation_indices=order[train_stop:validation_stop].copy(),
        test_indices=order[validation_stop:].copy(),
    )
    if not (
        len(result.train_indices)
        and len(result.validation_indices)
        and len(result.test_indices)
    ):
        raise ValueError("chronological fractions produced an empty split")
    return result


def _partition_by_dirichlet_labels(
    labels: np.ndarray,
    *,
    num_banks: int,
    alpha: float,
    seed: int,
) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    unique_labels = np.unique(labels)
    partition_indices: list[np.ndarray] = [[] for _ in range(num_banks)]

    for label in unique_labels:
        label_indices = np.flatnonzero(labels == label)
        selected = rng.permutation(label_indices)
        proportions = rng.dirichlet(np.full(num_banks, alpha))
        cumulative = np.floor(proportions * len(label_indices)).astype(np.int64)
        difference = len(label_indices) - int(cumulative.sum())
        for bank_index in range(difference):
            cumulative[bank_index % num_banks] += 1
        start = 0
        for bank_index, count in enumerate(cumulative):
            partition_indices[bank_index].extend(selected[start : start + int(count)].tolist())
            start += int(count)

    return [np.asarray(sorted(indices), dtype=np.int64) for indices in partition_indices]


def dirichlet_partition(
    bundle: DatasetBundle,
    *,
    indices: np.ndarray | None = None,
    alpha: float = 0.3,
    seed: int = 42,
    bank_ids: tuple[str, ...] = BANK_IDS,
) -> dict[str, np.ndarray]:
    """Reproducibly partition an allowed subset across five heterogeneous banks."""
    if alpha <= 0.0:
        raise ValueError("alpha must be positive")
    if len(bank_ids) != 5:
        raise ValueError("FEDGUARD D2 requires exactly five bank identities")
    selected_indices = (
        np.arange(bundle.num_samples, dtype=np.int64)
        if indices is None
        else np.asarray(indices, dtype=np.int64)
    )
    if len(selected_indices) == 0:
        raise ValueError("partition indices must not be empty")
    subsets = _partition_by_dirichlet_labels(
        bundle.labels[selected_indices],
        num_banks=len(bank_ids),
        alpha=alpha,
        seed=seed,
    )
    return {
        bank_id: selected_indices[subset]
        for bank_id, subset in zip(bank_ids, subsets, strict=True)
    }


def validate_no_overlap(*partitions: np.ndarray) -> None:
    """Raise if row indices overlap across protected partitions."""
    sets = [set(partition.tolist()) for partition in partitions]
    for left in range(len(sets)):
        for right in range(left + 1, len(sets)):
            overlap = sets[left] & sets[right]
            if overlap:
                raise ValueError(f"partition overlap detected ({len(overlap)} row indices)")


def sha256_bundle(bundle: DatasetBundle) -> str:
    """Hash canonical feature/label/timestamp arrays without persisting raw rows."""
    digest = hashlib.sha256()
    digest.update(bundle.features.astype(np.float32, copy=False).tobytes())
    digest.update(bundle.labels.astype(np.int64, copy=False).tobytes())
    digest.update(bundle.timestamps.astype(np.float64, copy=False).tobytes())
    return digest.hexdigest()


def write_partition_manifest(
    path: Path | str,
    *,
    dataset: DatasetBundle,
    partitions: dict[str, np.ndarray],
    seed: int,
    alpha: float,
    protected_split: ChronologicalSplit,
) -> Path:
    """Write a JSON manifest containing counts and hashes, not transaction rows."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    bank_counts: dict[str, Any] = {}
    for bank_id, indices in partitions.items():
        labels = dataset.labels[indices]
        bank_counts[bank_id] = {
            "row_count": int(len(indices)),
            "fraud_count": int(np.sum(labels == 1)),
            "legitimate_count": int(np.sum(labels == 0)),
        }
    manifest = {
        "schema_version": "1",
        "dataset_name": dataset.dataset_name,
        "dataset_sha256": sha256_bundle(dataset),
        "partition_method": "dirichlet_label_skew",
        "alpha": float(alpha),
        "seed": int(seed),
        "split_indices": {
            "train": protected_split.train_indices.tolist(),
            "validation": protected_split.validation_indices.tolist(),
            "test": protected_split.test_indices.tolist(),
        },
        "banks": bank_counts,
    }
    with target.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
    return target
