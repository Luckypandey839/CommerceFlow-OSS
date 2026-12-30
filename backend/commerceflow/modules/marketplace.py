"""Extension contracts only; no live marketplace integration is shipped."""
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Protocol

@dataclass(frozen=True)
class InventoryItem:
    channel: str
    sku: str
    available: int
    observed_at: datetime

@dataclass(frozen=True)
class OrderSummary:
    channel: str
    external_id: str
    currency: str
    total_minor_units: int
    placed_at: datetime

class MarketplaceAdapter(Protocol):
    """Implement with authorized APIs. Never embed credentials in source."""
    def inventory(self) -> Iterable[InventoryItem]: ...
    def orders(self, since: datetime) -> Iterable[OrderSummary]: ...
