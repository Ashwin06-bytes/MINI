"""ULB Credit Card Fraud dataset adapter and deterministic synthetic generator."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from fedguard.datasets.adapter import DatasetAdapter, DatasetBundle

ULB_V_FEATURES: list[str] = [f"V{i}" for i in range(1, 29)]
ULB_FEATURE_COLUMNS: list[str] = ["Time", *ULB_V_FEATURES, "Amount"]
ULB_ALL_COLUMNS: list[str] = [*ULB_FEATURE_COLUMNS, "Class"]


def generate_synthetic_ulb(
    n_samples: int = 5000,
    fraud_rate: float = 0.02,
    seed: int = 42,
    time_span_seconds: float = 172800.0,
) -> pd.DataFrame:
    """Generate a deterministic synthetic DataFrame matching the 30-feature ULB schema.

    Produces realistic class-conditional shifts on V1..V28 and Amount so downstream
    fraud models and drift/attack tests have meaningful signal.
    """
    if n_samples < 2:
        raise ValueError("n_samples must be at least 2")
    if not (0.0 < fraud_rate < 1.0):
        raise ValueError("fraud_rate must be strictly between 0 and 1")

    rng = np.random.default_rng(seed)
    n_fraud = max(1, min(n_samples - 1, int(round(n_samples * fraud_rate))))
    n_legit = n_samples - n_fraud

    labels = np.concatenate([np.zeros(n_legit, dtype=np.int64), np.ones(n_fraud, dtype=np.int64)])
    rng.shuffle(labels)

    # Monotonic non-decreasing timestamps across the simulated window
    timestamps = np.sort(rng.uniform(0.0, time_span_seconds, size=n_samples))

    # 28 PCA-like latent features with distinct fraud signature on a subset of components
    v_features = rng.normal(loc=0.0, scale=1.0, size=(n_samples, 28))
    fraud_mask = labels == 1
    fraud_shift = np.zeros(28, dtype=np.float64)
    fraud_shift[:6] = np.array([-2.2, 1.9, -2.5, 1.7, -1.5, -1.3])
    v_features[fraud_mask] = (
        rng.normal(loc=0.0, scale=1.25, size=(n_fraud, 28)) + fraud_shift
    )

    # Non-negative transaction amounts (heavy-tailed)
    amounts = np.exp(rng.normal(loc=3.3, scale=1.2, size=n_samples))
    amounts[fraud_mask] = np.exp(rng.normal(loc=4.1, scale=1.35, size=n_fraud))
    amounts = np.round(np.clip(amounts, 0.0, 25000.0), 2)

    data: dict[str, np.ndarray] = {"Time": np.round(timestamps, 2)}
    for idx, col in enumerate(ULB_V_FEATURES):
        data[col] = v_features[:, idx]
    data["Amount"] = amounts
    data["Class"] = labels
    return pd.DataFrame(data, columns=ULB_ALL_COLUMNS)


class ULBAdapter(DatasetAdapter):
    """Adapter for the ULB Credit Card Fraud dataset (30 numeric features + Class)."""

    def __init__(self, *, apply_log1p_amount: bool = False) -> None:
        self._apply_log1p_amount = apply_log1p_amount

    @property
    def name(self) -> str:
        return "ulb"

    @property
    def feature_names(self) -> list[str]:
        return list(ULB_FEATURE_COLUMNS)

    @property
    def target_column(self) -> str:
        return "Class"

    @property
    def time_column(self) -> str:
        return "Time"

    def load(
        self,
        path: Path | str | None = None,
        *,
        synthetic_if_missing: bool = False,
        n_samples: int = 5000,
        fraud_rate: float = 0.02,
        seed: int = 42,
        **_: Any,
    ) -> DatasetBundle:
        """Load ULB CSV from `path` or generate synthetic ULB data when permitted."""
        csv_path = Path(path) if path is not None else None
        if csv_path is not None and csv_path.exists():
            df = pd.read_csv(csv_path)
            source = str(csv_path)
        elif synthetic_if_missing or csv_path is None:
            df = generate_synthetic_ulb(
                n_samples=n_samples,
                fraud_rate=fraud_rate,
                seed=seed,
            )
            source = "synthetic_ulb"
        else:
            raise FileNotFoundError(f"ULB dataset file not found: {csv_path}")

        bundle = self.to_bundle(df)
        bundle.metadata["source"] = source
        return bundle

    def to_bundle(self, df: pd.DataFrame) -> DatasetBundle:
        """Validate ULB DataFrame and convert to canonical DatasetBundle."""
        self.validate_dataframe(df, ULB_ALL_COLUMNS)
        ordered = df.sort_values(self.time_column, kind="mergesort").reset_index(drop=True)

        features_df = ordered[ULB_FEATURE_COLUMNS].astype(np.float32).copy()
        if self._apply_log1p_amount:
            clipped = np.clip(features_df["Amount"].to_numpy(dtype=np.float32), 0.0, None)
            features_df["Amount"] = np.log1p(clipped)

        return DatasetBundle(
            features=features_df.to_numpy(dtype=np.float32),
            labels=ordered[self.target_column].to_numpy(dtype=np.int64),
            timestamps=ordered[self.time_column].to_numpy(dtype=np.float64),
            feature_names=self.feature_names,
            dataset_name=self.name,
            metadata={
                "apply_log1p_amount": self._apply_log1p_amount,
                "amount_column": "Amount",
                "amount_column_index": self.feature_names.index("Amount"),
                "log1p_amount_ready": True,
            },
        )
