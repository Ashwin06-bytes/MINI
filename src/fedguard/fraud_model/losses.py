"""Imbalanced binary classification losses: capped WeightedBCE and FocalLoss."""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn


def compute_capped_pos_weight(
    targets: np.ndarray | torch.Tensor,
    max_pos_weight: float = 50.0,
) -> float:
    """Compute ``min(neg_count / max(pos_count, 1), max_pos_weight)``."""
    if max_pos_weight <= 0:
        raise ValueError(f"max_pos_weight must be positive, got {max_pos_weight}")
    if isinstance(targets, torch.Tensor):
        y = targets.detach().cpu().numpy()
    else:
        y = np.asarray(targets)
    y_bin = (y > 0.5).astype(np.int64)
    pos_count = int(y_bin.sum())
    neg_count = int(y_bin.size - pos_count)
    if pos_count == 0:
        return float(max_pos_weight)
    raw_weight = neg_count / pos_count
    return float(min(max(raw_weight, 1.0), max_pos_weight))


def _align_logits_and_targets(
    logits: torch.Tensor,
    targets: torch.Tensor,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Ensure logits and float targets share a compatible shape."""
    tgt = targets.to(dtype=logits.dtype, device=logits.device)
    if logits.ndim == 2 and logits.shape[1] == 1 and tgt.ndim == 1:
        tgt = tgt.unsqueeze(1)
    elif tgt.ndim == 2 and tgt.shape[1] == 1 and logits.ndim == 1:
        logits = logits.unsqueeze(1)
    return logits, tgt


class WeightedBCE(nn.Module):
    """Binary cross-entropy with logits and a capped positive-class weight."""

    def __init__(
        self,
        pos_weight: float | None = None,
        max_pos_weight: float = 50.0,
        reduction: str = "mean",
    ) -> None:
        super().__init__()
        if max_pos_weight <= 0:
            raise ValueError(f"max_pos_weight must be positive, got {max_pos_weight}")
        if pos_weight is not None and pos_weight <= 0:
            raise ValueError(f"pos_weight must be positive, got {pos_weight}")
        self.max_pos_weight = float(max_pos_weight)
        self.reduction = reduction
        initial_weight = (
            min(float(pos_weight), self.max_pos_weight) if pos_weight is not None else 1.0
        )
        self.register_buffer(
            "pos_weight_tensor",
            torch.tensor([initial_weight], dtype=torch.float32),
        )
        self._explicit_pos_weight = pos_weight is not None

    @property
    def pos_weight(self) -> float:
        """Return effective capped positive weight."""
        return float(self.pos_weight_tensor.item())

    def set_pos_weight_from_targets(self, targets: np.ndarray | torch.Tensor) -> float:
        """Update ``pos_weight`` from target label distribution, capped at ``max_pos_weight``."""
        weight = compute_capped_pos_weight(targets, max_pos_weight=self.max_pos_weight)
        self.pos_weight_tensor.fill_(weight)
        return weight

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """Compute capped weighted BCE loss from raw logits."""
        aligned_logits, aligned_targets = _align_logits_and_targets(logits, targets)
        weight = self.pos_weight_tensor.to(device=aligned_logits.device, dtype=aligned_logits.dtype)
        return F.binary_cross_entropy_with_logits(
            aligned_logits,
            aligned_targets,
            pos_weight=weight,
            reduction=self.reduction,
        )


class FocalLoss(nn.Module):
    """Binary Focal Loss operating directly on raw logits."""

    def __init__(
        self,
        alpha: float | None = 0.25,
        gamma: float = 2.0,
        reduction: str = "mean",
    ) -> None:
        super().__init__()
        if alpha is not None and not (0.0 < alpha < 1.0):
            raise ValueError(f"alpha must be in (0, 1) or None, got {alpha}")
        if gamma < 0.0:
            raise ValueError(f"gamma must be non-negative, got {gamma}")
        if reduction not in {"mean", "sum", "none"}:
            raise ValueError(f"Unsupported reduction: {reduction}")
        self.alpha = alpha
        self.gamma = float(gamma)
        self.reduction = reduction

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """Compute binary focal loss from raw logits."""
        aligned_logits, aligned_targets = _align_logits_and_targets(logits, targets)
        bce = F.binary_cross_entropy_with_logits(
            aligned_logits, aligned_targets, reduction="none"
        )
        probs = torch.sigmoid(aligned_logits)
        p_t = probs * aligned_targets + (1.0 - probs) * (1.0 - aligned_targets)
        modulating = (1.0 - p_t).clamp(min=0.0, max=1.0).pow(self.gamma)

        if self.alpha is not None:
            alpha_t = self.alpha * aligned_targets + (1.0 - self.alpha) * (1.0 - aligned_targets)
            loss = alpha_t * modulating * bce
        else:
            loss = modulating * bce

        if self.reduction == "mean":
            return loss.mean()
        if self.reduction == "sum":
            return loss.sum()
        return loss
