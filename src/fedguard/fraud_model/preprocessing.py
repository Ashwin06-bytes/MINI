"""Stateless preprocessing and privacy-preserving Round-0 scaler aggregation."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def apply_log1p_amount(
    features: np.ndarray | pd.DataFrame,
    amount_index: int = -1,
    amount_column: str = "Amount",
) -> np.ndarray | pd.DataFrame:
    """Apply stateless ``log1p`` transform to the transaction amount feature.

    Negative amounts (if any appear due to upstream noise) are clipped at ``0.0``
    before applying ``np.log1p`` so outputs remain finite.
    """
    if isinstance(features, pd.DataFrame):
        out = features.copy()
        if amount_column in out.columns:
            vals = np.clip(out[amount_column].to_numpy(dtype=np.float64), 0.0, None)
            out[amount_column] = np.log1p(vals)
        return out

    arr = np.asarray(features, dtype=np.float64).copy()
    if arr.ndim == 1:
        arr[amount_index] = float(np.log1p(max(float(arr[amount_index]), 0.0)))
    elif arr.ndim == 2:
        vals = np.clip(arr[:, amount_index], 0.0, None)
        arr[:, amount_index] = np.log1p(vals)
    else:
        raise ValueError(f"Expected 1D or 2D array, got shape {arr.shape}")
    return arr


@dataclass(frozen=True)
class BankFeatureStats:
    """Privacy-preserving sufficient statistics from a single bank (zero raw rows)."""

    bank_id: str
    count: int
    sum_vec: np.ndarray
    sum_sq_vec: np.ndarray

    def __post_init__(self) -> None:
        if self.count < 0:
            raise ValueError(f"count must be non-negative, got {self.count}")
        sum_arr = np.asarray(self.sum_vec, dtype=np.float64)
        sum_sq_arr = np.asarray(self.sum_sq_vec, dtype=np.float64)
        if sum_arr.ndim != 1 or sum_sq_arr.ndim != 1:
            raise ValueError("sum_vec and sum_sq_vec must be 1D vectors")
        if sum_arr.shape != sum_sq_arr.shape:
            raise ValueError("sum_vec and sum_sq_vec must have identical shapes")
        object.__setattr__(self, "sum_vec", sum_arr)
        object.__setattr__(self, "sum_sq_vec", sum_sq_arr)

    @property
    def num_features(self) -> int:
        """Return feature dimensionality."""
        return int(self.sum_vec.shape[0])

    def to_dict(self) -> dict[str, Any]:
        """Serialize statistics to a JSON-compatible dictionary."""
        return {
            "bank_id": self.bank_id,
            "count": int(self.count),
            "sum_vec": self.sum_vec.tolist(),
            "sum_sq_vec": self.sum_sq_vec.tolist(),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> BankFeatureStats:
        """Deserialize statistics from a dictionary."""
        return cls(
            bank_id=str(payload["bank_id"]),
            count=int(payload["count"]),
            sum_vec=np.asarray(payload["sum_vec"], dtype=np.float64),
            sum_sq_vec=np.asarray(payload["sum_sq_vec"], dtype=np.float64),
        )


def compute_local_feature_stats(
    features: np.ndarray,
    bank_id: str = "bank",
    apply_log1p: bool = True,
    amount_index: int = -1,
) -> BankFeatureStats:
    """Compute local ``(count, sum, sum_sq)`` vectors for a bank without exposing raw rows."""
    arr = np.asarray(features, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[0] == 0:
        raise ValueError("features must be a non-empty 2D array")
    if apply_log1p:
        arr = np.asarray(apply_log1p_amount(arr, amount_index=amount_index), dtype=np.float64)
    return BankFeatureStats(
        bank_id=bank_id,
        count=int(arr.shape[0]),
        sum_vec=arr.sum(axis=0),
        sum_sq_vec=np.square(arr).sum(axis=0),
    )


@dataclass(frozen=True)
class GlobalScalerParams:
    """Global feature standardization parameters aggregated across banks."""

    mean: np.ndarray
    std: np.ndarray
    total_count: int
    num_features: int
    eps: float = 1e-8
    amount_index: int | None = -1
    apply_log1p: bool = True

    def __post_init__(self) -> None:
        mean_arr = np.asarray(self.mean, dtype=np.float64)
        std_arr = np.asarray(self.std, dtype=np.float64)
        if mean_arr.shape != (self.num_features,) or std_arr.shape != (self.num_features,):
            raise ValueError("mean and std must match num_features")
        object.__setattr__(self, "mean", mean_arr)
        object.__setattr__(self, "std", std_arr)

    def transform(self, features: np.ndarray) -> np.ndarray:
        """Apply optional ``log1p(Amount)`` and global z-score standardization."""
        arr = np.asarray(features, dtype=np.float64)
        was_1d = arr.ndim == 1
        if was_1d:
            arr = arr.reshape(1, -1)
        elif arr.ndim != 2:
            raise ValueError(f"Expected 1D or 2D array, got shape {arr.shape}")

        if arr.shape[1] != self.num_features:
            raise ValueError(f"Expected {self.num_features} features, got {arr.shape[1]}")

        if self.apply_log1p and self.amount_index is not None:
            arr = np.asarray(
                apply_log1p_amount(arr, amount_index=self.amount_index),
                dtype=np.float64,
            )

        scaled = (arr - self.mean) / self.std
        return scaled[0] if was_1d else scaled

    def inverse_transform(self, scaled: np.ndarray) -> np.ndarray:
        """Invert z-score standardization (returns log1p-space for Amount if enabled)."""
        arr = np.asarray(scaled, dtype=np.float64)
        return arr * self.std + self.mean

    def to_dict(self) -> dict[str, Any]:
        """Serialize scaler parameters to a JSON-compatible dictionary."""
        return {
            "mean": self.mean.tolist(),
            "std": self.std.tolist(),
            "total_count": int(self.total_count),
            "num_features": int(self.num_features),
            "eps": float(self.eps),
            "amount_index": self.amount_index,
            "apply_log1p": bool(self.apply_log1p),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> GlobalScalerParams:
        """Deserialize scaler parameters from a dictionary."""
        return cls(
            mean=np.asarray(payload["mean"], dtype=np.float64),
            std=np.asarray(payload["std"], dtype=np.float64),
            total_count=int(payload["total_count"]),
            num_features=int(payload["num_features"]),
            eps=float(payload.get("eps", 1e-8)),
            amount_index=payload.get("amount_index", -1),
            apply_log1p=bool(payload.get("apply_log1p", True)),
        )

    def save(self, path: Path | str) -> Path:
        """Write scaler parameters to ``scaler_params.json``."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as handle:
            json.dump(self.to_dict(), handle, indent=2)
        return target

    @classmethod
    def load(cls, path: Path | str) -> GlobalScalerParams:
        """Load scaler parameters from ``scaler_params.json``."""
        target = Path(path)
        with target.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return cls.from_dict(payload)


class Round0ScalerAggregator:
    """Compute global mean and std from per-bank ``(count, sum, sum_sq)`` vectors."""

    def __init__(
        self,
        eps: float = 1e-8,
        amount_index: int | None = -1,
        apply_log1p: bool = True,
    ) -> None:
        self.eps = eps
        self.amount_index = amount_index
        self.apply_log1p = apply_log1p

    def aggregate(
        self,
        bank_stats: Sequence[BankFeatureStats],
        save_path: Path | str | None = None,
    ) -> GlobalScalerParams:
        """Aggregate per-bank sufficient statistics into global mean and std.

        Constant features (``std < eps``) use a scale of ``1.0`` so zero-variance
        columns map cleanly to ``0.0`` without amplifying floating-point noise.
        """
        if not bank_stats:
            raise ValueError("bank_stats must contain at least one bank's statistics")

        num_features = bank_stats[0].num_features
        total_count = 0
        total_sum = np.zeros(num_features, dtype=np.float64)
        total_sum_sq = np.zeros(num_features, dtype=np.float64)

        for stats in bank_stats:
            if stats.num_features != num_features:
                raise ValueError(
                    f"Feature count mismatch for {stats.bank_id}: "
                    f"expected {num_features}, got {stats.num_features}"
                )
            total_count += stats.count
            total_sum += stats.sum_vec
            total_sum_sq += stats.sum_sq_vec

        if total_count <= 0:
            raise ValueError("Total sample count across banks must be positive")

        mean = total_sum / total_count
        variance = np.maximum((total_sum_sq / total_count) - np.square(mean), 0.0)
        std = np.sqrt(variance)
        std = np.where(std < self.eps, 1.0, std)

        params = GlobalScalerParams(
            mean=mean,
            std=std,
            total_count=total_count,
            num_features=num_features,
            eps=self.eps,
            amount_index=self.amount_index,
            apply_log1p=self.apply_log1p,
        )
        if save_path is not None:
            params.save(save_path)
        return params
