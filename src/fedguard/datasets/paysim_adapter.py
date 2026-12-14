"""PaySim mobile money fraud dataset adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from fedguard.datasets.adapter import DatasetAdapter, DatasetBundle

DEFAULT_PAYSIM_FILENAME = "PS_20174392719_1491204439457_log.csv"

PAYSIM_RAW_REQUIRED_COLUMNS: list[str] = [
    "step",
    "type",
    "amount",
    "nameOrig",
    "oldbalanceOrg",
    "newbalanceOrig",
    "nameDest",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
]

PAYSIM_TX_TYPES: tuple[str, ...] = ("CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER")

PAYSIM_FEATURE_COLUMNS: list[str] = [
    "step",
    "amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
    "errorBalanceOrig",
    "errorBalanceDest",
    "orig_is_merchant",
    "dest_is_merchant",
    *[f"type_{tx_type}" for tx_type in PAYSIM_TX_TYPES],
]


def generate_synthetic_paysim(
    n_samples: int = 2000,
    fraud_rate: float = 0.02,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate a deterministic synthetic DataFrame matching the PaySim CSV schema."""
    if n_samples < 2:
        raise ValueError("n_samples must be at least 2")
    if not (0.0 < fraud_rate < 1.0):
        raise ValueError("fraud_rate must be strictly between 0 and 1")

    rng = np.random.default_rng(seed)
    n_fraud = max(1, min(n_samples - 1, int(round(n_samples * fraud_rate))))
    labels = np.zeros(n_samples, dtype=np.int64)
    labels[:n_fraud] = 1
    rng.shuffle(labels)

    steps = np.sort(rng.integers(1, 744, size=n_samples))
    tx_types = rng.choice(PAYSIM_TX_TYPES, size=n_samples, p=[0.22, 0.35, 0.03, 0.32, 0.08])
    fraud_mask = labels == 1
    tx_types[fraud_mask] = rng.choice(["TRANSFER", "CASH_OUT"], size=n_fraud)

    amounts = np.round(np.exp(rng.normal(loc=8.5, scale=1.4, size=n_samples)), 2)
    amounts[fraud_mask] = np.round(np.exp(rng.normal(loc=10.5, scale=1.2, size=n_fraud)), 2)

    old_orig = np.round(amounts * rng.uniform(1.0, 5.0, size=n_samples), 2)
    new_orig = np.maximum(0.0, np.round(old_orig - amounts, 2))
    old_dest = np.round(rng.uniform(0.0, 500000.0, size=n_samples), 2)
    new_dest = np.round(old_dest + amounts, 2)
    # Fraudulent accounts are often drained to 0
    new_orig[fraud_mask] = 0.0

    orig_ids = [f"C{1000000 + i}" for i in range(n_samples)]
    dest_ids = [
        f"M{2000000 + i}" if t == "PAYMENT" else f"C{2000000 + i}"
        for i, t in enumerate(tx_types)
    ]

    return pd.DataFrame(
        {
            "step": steps,
            "type": tx_types,
            "amount": amounts,
            "nameOrig": orig_ids,
            "oldbalanceOrg": old_orig,
            "newbalanceOrig": new_orig,
            "nameDest": dest_ids,
            "oldbalanceDest": old_dest,
            "newbalanceDest": new_dest,
            "isFraud": labels,
            "isFlaggedFraud": np.zeros(n_samples, dtype=np.int64),
        }
    )


class PaySimAdapter(DatasetAdapter):
    """Adapter for the PaySim financial transaction dataset."""

    def __init__(self, *, apply_log1p_amount: bool = False) -> None:
        self._apply_log1p_amount = apply_log1p_amount

    @property
    def name(self) -> str:
        return "paysim"

    @property
    def feature_names(self) -> list[str]:
        return list(PAYSIM_FEATURE_COLUMNS)

    @property
    def target_column(self) -> str:
        return "isFraud"

    @property
    def time_column(self) -> str:
        return "step"

    def load(
        self,
        path: Path | str | None = None,
        *,
        max_rows: int | None = None,
        synthetic_if_missing: bool = False,
        n_samples: int = 2000,
        fraud_rate: float = 0.02,
        seed: int = 42,
        **_: Any,
    ) -> DatasetBundle:
        """Load PaySim CSV if present, optionally bounded by `max_rows`."""
        csv_path = Path(path) if path is not None else Path(DEFAULT_PAYSIM_FILENAME)
        if csv_path.exists():
            df = pd.read_csv(csv_path, nrows=max_rows)
            source = str(csv_path)
        elif synthetic_if_missing:
            df = generate_synthetic_paysim(
                n_samples=n_samples,
                fraud_rate=fraud_rate,
                seed=seed,
            )
            source = "synthetic_paysim"
        else:
            raise FileNotFoundError(f"PaySim dataset file not found: {csv_path}")

        bundle = self.to_bundle(df)
        bundle.metadata["source"] = source
        return bundle

    def to_bundle(self, df: pd.DataFrame) -> DatasetBundle:
        """Transform raw PaySim rows into purely numeric features without string IDs."""
        self.validate_dataframe(df, PAYSIM_RAW_REQUIRED_COLUMNS)
        ordered = df.sort_values(self.time_column, kind="mergesort").reset_index(drop=True)

        amount = ordered["amount"].to_numpy(dtype=np.float64)
        old_orig = ordered["oldbalanceOrg"].to_numpy(dtype=np.float64)
        new_orig = ordered["newbalanceOrig"].to_numpy(dtype=np.float64)
        old_dest = ordered["oldbalanceDest"].to_numpy(dtype=np.float64)
        new_dest = ordered["newbalanceDest"].to_numpy(dtype=np.float64)

        feature_dict: dict[str, np.ndarray] = {
            "step": ordered["step"].to_numpy(dtype=np.float32),
            "amount": (
                np.log1p(np.clip(amount, 0.0, None)).astype(np.float32)
                if self._apply_log1p_amount
                else amount.astype(np.float32)
            ),
            "oldbalanceOrg": old_orig.astype(np.float32),
            "newbalanceOrig": new_orig.astype(np.float32),
            "oldbalanceDest": old_dest.astype(np.float32),
            "newbalanceDest": new_dest.astype(np.float32),
            "errorBalanceOrig": (new_orig + amount - old_orig).astype(np.float32),
            "errorBalanceDest": (old_dest + amount - new_dest).astype(np.float32),
            "orig_is_merchant": ordered["nameOrig"].astype(str).str.startswith("M").to_numpy(
                dtype=np.float32
            ),
            "dest_is_merchant": ordered["nameDest"].astype(str).str.startswith("M").to_numpy(
                dtype=np.float32
            ),
        }

        tx_series = ordered["type"].astype(str)
        for tx_type in PAYSIM_TX_TYPES:
            feature_dict[f"type_{tx_type}"] = (tx_series == tx_type).to_numpy(dtype=np.float32)

        feature_matrix = np.column_stack([feature_dict[col] for col in PAYSIM_FEATURE_COLUMNS])

        return DatasetBundle(
            features=feature_matrix.astype(np.float32),
            labels=ordered[self.target_column].to_numpy(dtype=np.int64),
            timestamps=ordered[self.time_column].to_numpy(dtype=np.float64),
            feature_names=self.feature_names,
            dataset_name=self.name,
            metadata={
                "apply_log1p_amount": self._apply_log1p_amount,
                "amount_column": "amount",
                "amount_column_index": self.feature_names.index("amount"),
                "log1p_amount_ready": True,
            },
        )
