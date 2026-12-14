"""Fraud detection models: FraudMLP, LogisticRegressionBaseline, and LightGBMBenchmark."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import lightgbm as lgb
import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from torch import nn


class FraudMLP(nn.Module):
    """Tabular fraud MLP outputting raw logits.

    Architecture:
    ``Linear(in_features, hidden_dim) -> LayerNorm -> SiLU -> Dropout(0.2)
    -> Linear(hidden_dim, 64) -> LayerNorm -> SiLU -> Dropout(0.2) -> Linear(64, 1)``.
    """

    def __init__(
        self,
        in_features: int = 30,
        hidden_dim: int = 128,
        bottleneck_dim: int = 64,
        dropout: float = 0.2,
    ) -> None:
        super().__init__()
        self.in_features = in_features
        self.hidden_dim = hidden_dim
        self.bottleneck_dim = bottleneck_dim
        self.dropout = dropout

        self.net = nn.Sequential(
            nn.Linear(in_features, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.SiLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, bottleneck_dim),
            nn.LayerNorm(bottleneck_dim),
            nn.SiLU(),
            nn.Dropout(dropout),
            nn.Linear(bottleneck_dim, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Return raw fraud logits of shape ``(batch_size, 1)``."""
        return self.net(x)

    @torch.no_grad()
    def predict_proba(self, x: torch.Tensor | np.ndarray) -> np.ndarray:
        """Return 1D fraud probabilities in ``[0, 1]``."""
        was_training = self.training
        self.eval()
        try:
            device = next(self.parameters()).device
            tensor = torch.as_tensor(x, dtype=torch.float32, device=device)
            if tensor.ndim == 1:
                tensor = tensor.unsqueeze(0)
            logits = self.forward(tensor)
            probs = torch.sigmoid(logits).squeeze(-1)
            return probs.detach().cpu().numpy()
        finally:
            if was_training:
                self.train()

    def get_weights(self) -> list[np.ndarray]:
        """Return model parameters as a list of NumPy arrays for federated exchange."""
        return [param.detach().cpu().numpy().copy() for param in self.state_dict().values()]

    def set_weights(self, weights: Sequence[np.ndarray]) -> None:
        """Load model parameters from a sequence of NumPy arrays."""
        keys = list(self.state_dict().keys())
        if len(weights) != len(keys):
            raise ValueError(f"Expected {len(keys)} weight arrays, got {len(weights)}")
        state_dict = {
            key: torch.as_tensor(arr, dtype=self.state_dict()[key].dtype)
            for key, arr in zip(keys, weights, strict=True)
        }
        self.load_state_dict(state_dict, strict=True)


class LogisticRegressionBaseline:
    """Scikit-learn logistic regression baseline for tabular fraud detection."""

    def __init__(
        self,
        max_iter: int = 1000,
        class_weight: str | dict[int, float] | None = "balanced",
        c_reg: float = 1.0,
        random_state: int = 42,
    ) -> None:
        self.model = LogisticRegression(
            C=c_reg,
            max_iter=max_iter,
            class_weight=class_weight,
            random_state=random_state,
        )
        self._is_fitted = False

    def fit(self, x_train: np.ndarray, y_train: np.ndarray) -> LogisticRegressionBaseline:
        """Fit logistic regression on standardized features."""
        self.model.fit(np.asarray(x_train, dtype=np.float64), np.asarray(y_train, dtype=np.int64))
        self._is_fitted = True
        return self

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        """Return 1D positive-class (fraud) probabilities."""
        if not self._is_fitted:
            raise RuntimeError("LogisticRegressionBaseline must be fitted before predict_proba")
        probs = self.model.predict_proba(np.asarray(x, dtype=np.float64))
        return probs[:, 1]

    def predict(self, x: np.ndarray, threshold: float = 0.5) -> np.ndarray:
        """Return binary fraud predictions at ``threshold``."""
        return (self.predict_proba(x) >= threshold).astype(np.int64)


class LightGBMBenchmark:
    """Centralized/local LightGBM gradient-boosted benchmark for fraud detection."""

    def __init__(
        self,
        n_estimators: int = 200,
        learning_rate: float = 0.05,
        num_leaves: int = 31,
        class_weight: str | dict[int, float] | None = "balanced",
        random_state: int = 42,
        n_jobs: int = 1,
        **kwargs: Any,
    ) -> None:
        self.model = lgb.LGBMClassifier(
            n_estimators=n_estimators,
            learning_rate=learning_rate,
            num_leaves=num_leaves,
            class_weight=class_weight,
            random_state=random_state,
            n_jobs=n_jobs,
            verbose=-1,
            **kwargs,
        )
        self._is_fitted = False

    def fit(
        self,
        x_train: np.ndarray,
        y_train: np.ndarray,
        eval_set: Sequence[tuple[np.ndarray, np.ndarray]] | None = None,
    ) -> LightGBMBenchmark:
        """Fit LightGBM classifier on tabular features."""
        x_arr = np.asarray(x_train, dtype=np.float32)
        y_arr = np.asarray(y_train, dtype=np.int64)
        if eval_set is not None:
            formatted_eval = [
                (np.asarray(xv, dtype=np.float32), np.asarray(yv, dtype=np.int64))
                for xv, yv in eval_set
            ]
            self.model.fit(x_arr, y_arr, eval_set=formatted_eval)
        else:
            self.model.fit(x_arr, y_arr)
        self._is_fitted = True
        return self

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        """Return 1D positive-class (fraud) probabilities."""
        if not self._is_fitted:
            raise RuntimeError("LightGBMBenchmark must be fitted before predict_proba")
        probs = self.model.predict_proba(np.asarray(x, dtype=np.float32))
        return probs[:, 1]

    def predict(self, x: np.ndarray, threshold: float = 0.5) -> np.ndarray:
        """Return binary fraud predictions at ``threshold``."""
        return (self.predict_proba(x) >= threshold).astype(np.int64)

    def feature_importances(self) -> np.ndarray:
        """Return split-based feature importances."""
        if not self._is_fitted:
            raise RuntimeError("LightGBMBenchmark must be fitted before reading importances")
        return np.asarray(self.model.feature_importances_, dtype=np.float64)
