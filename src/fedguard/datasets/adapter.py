"""Dataset adapter interfaces and canonical tabular dataset containers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


@dataclass(slots=True)
class DatasetBundle:
    """Canonical in-memory representation of a tabular fraud dataset."""

    features: np.ndarray
    labels: np.ndarray
    timestamps: np.ndarray
    feature_names: list[str]
    dataset_name: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.features = np.asarray(self.features, dtype=np.float32)
        self.labels = np.asarray(self.labels, dtype=np.int64)
        self.timestamps = np.asarray(self.timestamps, dtype=np.float64)

        if self.features.ndim != 2:
            raise ValueError(f"Expected 2D features array, got shape {self.features.shape}")
        n_rows, n_cols = self.features.shape
        if self.labels.shape != (n_rows,):
            raise ValueError(
                f"Labels shape {self.labels.shape} does not match feature rows ({n_rows},)"
            )
        if self.timestamps.shape != (n_rows,):
            raise ValueError(
                f"Timestamps shape {self.timestamps.shape} does not match feature rows ({n_rows},)"
            )
        if len(self.feature_names) != n_cols:
            raise ValueError(
                f"feature_names length ({len(self.feature_names)}) != feature columns ({n_cols})"
            )

    @property
    def num_samples(self) -> int:
        return int(self.features.shape[0])

    @property
    def num_features(self) -> int:
        return int(self.features.shape[1])

    @property
    def fraud_count(self) -> int:
        return int(np.sum(self.labels == 1))

    @property
    def fraud_rate(self) -> float:
        if self.num_samples == 0:
            return 0.0
        return float(self.fraud_count / self.num_samples)

    def subset(self, indices: np.ndarray, *, tag: str | None = None) -> DatasetBundle:
        """Return a new DatasetBundle restricted to the given row indices."""
        idx = np.asarray(indices, dtype=np.int64)
        meta = dict(self.metadata)
        if tag is not None:
            meta["split_tag"] = tag
        return DatasetBundle(
            features=self.features[idx].copy(),
            labels=self.labels[idx].copy(),
            timestamps=self.timestamps[idx].copy(),
            feature_names=list(self.feature_names),
            dataset_name=self.dataset_name,
            metadata=meta,
        )


class DatasetAdapter(ABC):
    """Abstract base class for dataset-specific ingestion and schema normalization."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Short identifier for this dataset adapter."""

    @property
    @abstractmethod
    def feature_names(self) -> list[str]:
        """Ordered list of numeric feature column names produced by this adapter."""

    @property
    @abstractmethod
    def target_column(self) -> str:
        """Name of the binary fraud target column (0=legitimate, 1=fraud)."""

    @property
    @abstractmethod
    def time_column(self) -> str:
        """Name of the monotonic temporal ordering column."""

    @abstractmethod
    def load(self, path: Path | str | None = None, **kwargs: Any) -> DatasetBundle:
        """Load dataset from disk (or synthetic fallback if configured) into DatasetBundle."""

    @abstractmethod
    def to_bundle(self, df: pd.DataFrame) -> DatasetBundle:
        """Transform a validated DataFrame into a canonical DatasetBundle."""

    def validate_dataframe(self, df: pd.DataFrame, required_columns: list[str]) -> None:
        """Verify required columns exist and dataframe is non-empty."""
        if df.empty:
            raise ValueError(f"{self.name}: loaded dataframe is empty")
        missing = [col for col in required_columns if col not in df.columns]
        if missing:
            raise ValueError(f"{self.name}: missing required columns: {missing}")
