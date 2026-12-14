"""Integrated Gradients inference attribution adapter."""

from __future__ import annotations

import numpy as np
import torch

from fedguard.fraud_model.models import FraudMLP


def integrated_gradients(
    model: FraudMLP,
    features: np.ndarray,
    *,
    baseline: np.ndarray | None = None,
    steps: int = 32,
) -> np.ndarray:
    """Approximate input attributions for the positive fraud logit."""
    if steps < 2:
        raise ValueError("steps must be at least two")
    x = np.asarray(features, dtype=np.float32)
    was_training = model.training
    model.eval()
    if x.ndim == 1:
        x = x.reshape(1, -1)
    if x.ndim != 2:
        raise ValueError("features must be a 1D or 2D array")
    if baseline is None:
        baseline_arr = np.zeros_like(x, dtype=np.float32)
    else:
        baseline_arr = np.asarray(baseline, dtype=np.float32)
        if baseline_arr.shape != x.shape:
            baseline_arr = np.broadcast_to(baseline_arr, x.shape).astype(np.float32)

    device = next(model.parameters()).device
    baseline_tensor = torch.as_tensor(baseline_arr, dtype=torch.float32, device=device)
    input_tensor = torch.as_tensor(x, dtype=torch.float32, device=device)
    difference = input_tensor - baseline_tensor
    accumulated = torch.zeros_like(input_tensor)

    for step in range(1, steps + 1):
        alpha = step / steps
        interpolated = (baseline_tensor + alpha * difference).detach().requires_grad_(True)
        logits = model(interpolated)
        if logits.shape[-1] != 1:
            raise ValueError("FraudMLP must output one fraud logit")
        gradients = torch.autograd.grad(
            outputs=logits.sum(),
            inputs=interpolated,
            create_graph=False,
        )[0]
        accumulated += gradients

    attributions = difference * accumulated / steps
    result = attributions.detach().cpu().numpy()
    if was_training:
        model.train()
    return result
