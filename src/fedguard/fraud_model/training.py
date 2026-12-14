"""CPU-friendly local FraudMLP training and deterministic evaluation loops."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from fedguard.fraud_model.losses import WeightedBCE, compute_capped_pos_weight
from fedguard.fraud_model.models import FraudMLP


@dataclass(frozen=True)
class TrainingConfig:
    epochs: int = 3
    batch_size: int = 128
    learning_rate: float = 1e-3
    seed: int = 42
    max_grad_norm: float | None = 5.0
    fedprox_mu: float = 0.0


def set_reproducible_seed(seed: int) -> None:
    """Seed Python, NumPy and PyTorch for repeatable CPU smoke training."""
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def train_local_model(
    model: FraudMLP,
    features: np.ndarray,
    labels: np.ndarray,
    *,
    config: TrainingConfig | None = None,
    global_weights: list[np.ndarray] | None = None,
) -> tuple[FraudMLP, float]:
    """Train one bank-local model without mutating shared global weight objects."""
    cfg = config or TrainingConfig()
    set_reproducible_seed(cfg.seed)
    x = np.asarray(features, dtype=np.float32)
    y = np.asarray(labels, dtype=np.float32)
    if x.ndim != 2 or y.ndim != 1 or x.shape[0] != y.shape[0]:
        raise ValueError("features and labels must be aligned 2D/1D arrays")
    if len(x) == 0:
        raise ValueError("cannot train on an empty local dataset")

    device = torch.device("cpu")
    model = model.to(device)
    model.train()
    loader = DataLoader(
        TensorDataset(torch.from_numpy(x), torch.from_numpy(y)),
        batch_size=min(cfg.batch_size, len(x)),
        shuffle=True,
        generator=torch.Generator().manual_seed(cfg.seed),
    )
    loss_fn = WeightedBCE(pos_weight=compute_capped_pos_weight(y, max_pos_weight=50.0))
    optimizer = torch.optim.Adam(model.parameters(), lr=cfg.learning_rate)

    global_tensors: list[torch.Tensor] = []
    if cfg.fedprox_mu > 0.0:
        if global_weights is None:
            raise ValueError("global_weights are required when FedProx mu is positive")
        global_tensors = [
            torch.as_tensor(weight, dtype=torch.float32, device=device)
            for weight in global_weights
        ]

    final_loss = 0.0
    for _ in range(cfg.epochs):
        epoch_loss = 0.0
        for batch_x, batch_y in loader:
            batch_x = batch_x.to(device)
            batch_y = batch_y.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(batch_x)
            loss = loss_fn(logits, batch_y)
            if cfg.fedprox_mu > 0.0:
                proximal = torch.zeros((), dtype=torch.float32, device=device)
                for parameter, reference in zip(model.parameters(), global_tensors, strict=True):
                    proximal = proximal + torch.sum((parameter - reference) ** 2)
                loss = loss + (cfg.fedprox_mu / 2.0) * proximal
            loss.backward()
            if cfg.max_grad_norm is not None:
                nn.utils.clip_grad_norm_(model.parameters(), cfg.max_grad_norm)
            optimizer.step()
            epoch_loss += float(loss.detach().cpu().item())
        final_loss = epoch_loss / max(len(loader), 1)
    return model, final_loss
