"""Framework-neutral federated packets and aggregation primitives."""

from fedguard.federated.aggregation import (
    coordinate_median,
    fedavg,
    guarded_multi_krum,
    trimmed_mean,
)
from fedguard.federated.packet import BankUpdatePacket

__all__ = [
    "BankUpdatePacket",
    "coordinate_median",
    "fedavg",
    "guarded_multi_krum",
    "trimmed_mean",
]
