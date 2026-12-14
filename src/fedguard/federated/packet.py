"""Framework-neutral federated update packet contract."""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass(frozen=True)
class BankUpdatePacket:
    bank_id: str
    round_id: int
    base_model_version: str
    scaler_version: str
    weights: list[np.ndarray]
    num_samples: int
    nonce: str
    drift_score: float = 0.0
    anomaly_score: float = 0.0
    staleness_rounds: int = 0
    metrics: dict[str, float] = field(default_factory=dict)
    compression: dict[str, Any] = field(default_factory=dict)
    signature: str = ""
    schema_version: str = "1"

    def __post_init__(self) -> None:
        if not self.bank_id:
            raise ValueError("bank_id is required")
        if self.round_id < 0:
            raise ValueError("round_id must be non-negative")
        if self.num_samples < 1:
            raise ValueError("num_samples must be positive")
        if not 0.0 <= self.drift_score <= 1.0:
            raise ValueError("drift_score must be between zero and one")
        if not 0.0 <= self.anomaly_score <= 1.0:
            raise ValueError("anomaly_score must be between zero and one")
        if not self.nonce:
            raise ValueError("nonce is required")

    def signing_payload(self) -> bytes:
        """Return canonical metadata and weight payload bytes for signing."""
        digest = hashlib.sha256()
        digest.update(self.schema_version.encode("utf-8"))
        digest.update(str(self.bank_id).encode("utf-8"))
        digest.update(str(self.round_id).encode("ascii"))
        digest.update(str(self.base_model_version).encode("utf-8"))
        digest.update(str(self.scaler_version).encode("utf-8"))
        digest.update(str(self.nonce).encode("utf-8"))
        for weight in self.weights:
            digest.update(np.asarray(weight, dtype=np.float32).tobytes())
        return digest.digest()

    def sign(self, secret: bytes) -> BankUpdatePacket:
        """Attach an HMAC-SHA256 signature without mutating raw data."""
        signature = hmac.new(secret, self.signing_payload(), hashlib.sha256).hexdigest()
        return BankUpdatePacket(
            **{
                **self.__dict__,
                "signature": signature,
            }
        )

    def verify_signature(self, secret: bytes) -> bool:
        """Verify packet signature in constant time."""
        if not self.signature:
            return False
        expected = hmac.new(secret, self.signing_payload(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, self.signature)
