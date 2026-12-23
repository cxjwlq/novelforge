from .ainovel import AiNovelAdapter
from .base import Adapter, AdapterStatus
from .harness import HarnessNovelAdapter

ALL_ADAPTERS = (HarnessNovelAdapter(), AiNovelAdapter())

__all__ = ["Adapter", "AdapterStatus", "ALL_ADAPTERS", "AiNovelAdapter", "HarnessNovelAdapter"]
