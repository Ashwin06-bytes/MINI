"""Bounded asynchronous federated update coordinator."""

from __future__ import annotations

import heapq
import threading
from dataclasses import dataclass
from time import monotonic

from fedguard.federated.packet import BankUpdatePacket


@dataclass(frozen=True)
class CoordinatorResult:
    round_id: int
    eligible: tuple[BankUpdatePacket, ...]
    delayed: tuple[BankUpdatePacket, ...]
    rejected: tuple[BankUpdatePacket, ...]


class AsyncCoordinator:
    """Queue, deduplicate and version-check asynchronous update packets."""

    def __init__(
        self,
        *,
        quorum: int = 3,
        timeout_seconds: float = 30.0,
        max_staleness_rounds: int = 5,
        model_version: str = "0",
        scaler_version: str = "0",
    ) -> None:
        if quorum < 1:
            raise ValueError("quorum must be positive")
        if timeout_seconds < 0.0:
            raise ValueError("timeout_seconds must be non-negative")
        self.quorum = quorum
        self.timeout_seconds = timeout_seconds
        self.max_staleness_rounds = max_staleness_rounds
        self.model_version = model_version
        self.scaler_version = scaler_version
        self._queue: list[tuple[float, int, BankUpdatePacket]] = []
        self._counter = 0
        self._seen_nonces: set[str] = set()
        self._lock = threading.Lock()

    def submit(self, packet: BankUpdatePacket) -> bool:
        """Submit a packet once; return False for duplicate or replay."""
        replay_key = f"{packet.bank_id}:{packet.nonce}"
        with self._lock:
            if replay_key in self._seen_nonces:
                return False
            self._seen_nonces.add(replay_key)
            heapq.heappush(
                self._queue,
                (monotonic(), self._counter, packet),
            )
            self._counter += 1
        return True

    def collect(self, round_id: int) -> CoordinatorResult:
        """Collect packets for a round until quorum or timeout semantics are met."""
        eligible: list[BankUpdatePacket] = []
        delayed: list[BankUpdatePacket] = []
        rejected: list[BankUpdatePacket] = []
        deadline = monotonic() + self.timeout_seconds

        while monotonic() < deadline:
            with self._lock:
                if not self._queue:
                    break
                _, _, packet = heapq.heappop(self._queue)
            if packet.round_id != round_id:
                delayed.append(packet)
            elif packet.base_model_version != self.model_version:
                delayed.append(packet)
            elif packet.scaler_version != self.scaler_version:
                delayed.append(packet)
            elif packet.staleness_rounds > self.max_staleness_rounds:
                rejected.append(packet)
            else:
                eligible.append(packet)
            if len(eligible) >= self.quorum:
                break

        return CoordinatorResult(
            round_id=round_id,
            eligible=tuple(eligible),
            delayed=tuple(delayed),
            rejected=tuple(rejected),
        )
