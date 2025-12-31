"""
LRU Cache Implementations: Perfect LRU vs Approximate LRU

Perfect LRU: Uses OrderedDict for exact LRU ordering
Approximate LRU: Redis-style sampling - picks N random keys and evicts the oldest
"""

import sys
import random
import time
from collections import OrderedDict
from typing import Optional, Any, Dict


class PerfectLRU:
    """
    Perfect LRU Cache using OrderedDict.

    Maintains exact access order. O(1) for all operations.
    Memory overhead: OrderedDict uses a doubly-linked list internally,
    storing prev/next pointers per entry.
    """

    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("Capacity must be positive")
        self.capacity = capacity
        self.cache: OrderedDict[str, Any] = OrderedDict()
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Optional[Any]:
        """Get value and mark as recently used."""
        if key in self.cache:
            self.cache.move_to_end(key)
            self.hits += 1
            return self.cache[key]
        self.misses += 1
        return None

    def put(self, key: str, value: Any) -> Optional[str]:
        """
        Insert or update key-value pair.
        Returns evicted key if eviction occurred, None otherwise.
        """
        evicted = None

        if key in self.cache:
            self.cache.move_to_end(key)
            self.cache[key] = value
        else:
            if len(self.cache) >= self.capacity:
                # Evict oldest (first item)
                evicted, _ = self.cache.popitem(last=False)
            self.cache[key] = value

        return evicted

    def __len__(self) -> int:
        return len(self.cache)

    def __contains__(self, key: str) -> bool:
        return key in self.cache

    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0

    def memory_usage(self) -> int:
        """
        Actual Python memory usage (includes Python object overhead).
        OrderedDict overhead per entry: ~100-120 bytes (Python 3.x)
        Includes: hash table entry, DLL node (prev/next pointers), key/value refs
        """
        base_size = sys.getsizeof(self.cache)
        # Approximate per-entry overhead for OrderedDict
        per_entry_overhead = 120  # bytes: DLL node + hash entry
        entries_overhead = len(self.cache) * per_entry_overhead
        return base_size + entries_overhead

    def theoretical_memory_overhead(self) -> int:
        """
        Theoretical memory overhead in a low-level language (like C).
        Perfect LRU needs ~16 bytes per key for doubly-linked list pointers:
        - 8 bytes for prev pointer
        - 8 bytes for next pointer
        """
        return len(self.cache) * 16  # prev + next pointers


class ApproximateLRU:
    """
    Approximate LRU Cache using random sampling (Redis-style).

    Instead of maintaining exact order, stores last-access timestamp per key.
    On eviction: randomly sample N keys and evict the one with oldest timestamp.

    Memory overhead: Only stores timestamp per key (8 bytes in theory) instead of
    linked list pointers (~16 bytes for prev/next).

    Note: In Python, we store (value, timestamp) tuples in a single dict.
    In Redis (C), the timestamp is stored as 24 bits in the object header.
    """

    def __init__(self, capacity: int, sample_size: int = 5):
        if capacity <= 0:
            raise ValueError("Capacity must be positive")
        if sample_size <= 0:
            raise ValueError("Sample size must be positive")

        self.capacity = capacity
        self.sample_size = sample_size
        # Store (value, timestamp) tuples in single dict to reduce Python overhead
        self.cache: Dict[str, tuple] = {}  # key -> (value, access_time)
        self.clock = 0  # Logical clock for timestamps
        self.hits = 0
        self.misses = 0

    def _get_timestamp(self) -> int:
        """Get next logical timestamp."""
        self.clock += 1
        return self.clock

    def get(self, key: str) -> Optional[Any]:
        """Get value and update access time."""
        if key in self.cache:
            value, _ = self.cache[key]
            self.cache[key] = (value, self._get_timestamp())
            self.hits += 1
            return value
        self.misses += 1
        return None

    def put(self, key: str, value: Any) -> Optional[str]:
        """
        Insert or update key-value pair.
        On eviction: sample random keys and evict the oldest among them.
        Returns evicted key if eviction occurred, None otherwise.
        """
        evicted = None

        if key in self.cache:
            self.cache[key] = (value, self._get_timestamp())
        else:
            if len(self.cache) >= self.capacity:
                evicted = self._evict_approximate_lru()
            self.cache[key] = (value, self._get_timestamp())

        return evicted

    def _evict_approximate_lru(self) -> str:
        """
        Sample random keys and evict the one with oldest access time.
        This is the core of Redis's approximate LRU algorithm.
        """
        keys = list(self.cache.keys())
        # Sample min(sample_size, available keys) random keys
        sample_count = min(self.sample_size, len(keys))
        sampled_keys = random.sample(keys, sample_count)

        # Find the key with oldest (smallest) access time
        oldest_key = min(sampled_keys, key=lambda k: self.cache[k][1])

        # Evict it
        del self.cache[oldest_key]

        return oldest_key

    def __len__(self) -> int:
        return len(self.cache)

    def __contains__(self, key: str) -> bool:
        return key in self.cache

    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0

    def memory_usage(self) -> int:
        """
        Actual Python memory usage (includes Python object overhead).
        """
        base_size = sys.getsizeof(self.cache)
        # Per-entry: dict entry + tuple overhead
        per_entry_overhead = 80 + 56  # dict entry + tuple with 2 elements
        entries_overhead = len(self.cache) * per_entry_overhead
        return base_size + entries_overhead

    def theoretical_memory_overhead(self) -> int:
        """
        Theoretical memory overhead in a low-level language (like Redis in C).
        Approximate LRU only needs ~3 bytes per key (24-bit timestamp in object header).
        """
        return len(self.cache) * 3  # 24-bit timestamp = 3 bytes


def get_true_lru_eviction(cache_keys: list, access_times: dict) -> str:
    """Helper to determine what true LRU would evict given access times."""
    return min(cache_keys, key=lambda k: access_times.get(k, 0))
