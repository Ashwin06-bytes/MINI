"""Small reproducible RDP accountant for update-level Gaussian DP."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class DpState:
    epsilon: float
    delta: float
    noise_multiplier: float
    sampled_steps: int


class RdpAccountant:
    """Compose Gaussian-RDP orders for a documented update-level mechanism.

    This is an accounting scaffold: it assumes full-batch client adjacencies.
    Sampling amplification must be supplied separately by the caller.
    """

    def __init__(
        self,
        *,
        noise_multiplier: float,
        delta: float,
        epsilon_limit: float | None = None,
        orders: tuple[float, ...] = tuple(range(2, 64)),
    ) -> None:
        if noise_multiplier <= 0.0:
            raise ValueError("noise_multiplier must be positive")
        if not 0.0 < delta < 1.0:
            raise ValueError("delta must be in (0, 1)")
        if epsilon_limit is not None and epsilon_limit <= 0.0:
            raise ValueError("epsilon_limit must be positive")
        if not orders:
            raise ValueError("at least one RDP order is required")
        self.noise_multiplier = float(noise_multiplier)
        self.delta = float(delta)
        self.epsilon_limit = epsilon_limit
        self.orders = tuple(float(order) for order in orders)
        self.steps = 0

    def add_step(self, count: int = 1) -> None:
        if count < 1:
            raise ValueError("count must be positive")
        if self.epsilon_limit is not None and self.get_epsilon() >= self.epsilon_limit:
            raise RuntimeError("DP epsilon budget is already exhausted")
        self.steps += count

    def get_epsilon(self) -> float:
        if self.steps == 0:
            return 0.0
        candidates: list[float] = []
        for alpha in self.orders:
            rdp = alpha / (2.0 * self.noise_multiplier**2)
            epsilon = rdp + math.log(1.0 / self.delta) / (alpha - 1.0)
            candidates.append(epsilon)
        return float(min(candidates) * self.steps)

    def can_participate(self) -> bool:
        if self.epsilon_limit is None:
            return True
        return self.get_epsilon() < self.epsilon_limit

    def state(self) -> DpState:
        return DpState(
            epsilon=self.get_epsilon(),
            delta=self.delta,
            noise_multiplier=self.noise_multiplier,
            sampled_steps=self.steps,
        )
