"""
Workload Generator for LRU Cache Benchmarks

Provides Zipf (power-law) distributed access patterns that simulate
realistic cache workloads where a small set of keys receive most accesses.
"""

import numpy as np
from typing import List


def zipf_workload(
    num_keys: int,
    num_ops: int,
    alpha: float = 1.0,
    seed: int = None
) -> List[int]:
    """
    Generate a Zipf-distributed workload of key accesses.

    Zipf distribution models real-world access patterns where:
    - A few keys are accessed very frequently
    - Most keys are accessed rarely
    - With alpha=1.0, follows ~80/20 rule (20% of keys get 80% of accesses)

    Args:
        num_keys: Total number of unique keys (key IDs: 0 to num_keys-1)
        num_ops: Number of operations (accesses) to generate
        alpha: Zipf distribution parameter (higher = more skewed)
                alpha=0: uniform distribution
                alpha=1: standard Zipf (80/20 rule)
                alpha=2: heavily skewed
        seed: Random seed for reproducibility

    Returns:
        List of key IDs representing the access sequence
    """
    if seed is not None:
        np.random.seed(seed)

    # NumPy's zipf requires alpha > 1, so we use a custom implementation
    # that supports alpha >= 0
    if alpha == 0:
        # Uniform distribution
        return list(np.random.randint(0, num_keys, size=num_ops))

    # Generate Zipf weights
    ranks = np.arange(1, num_keys + 1)
    weights = 1.0 / np.power(ranks, alpha)
    weights /= weights.sum()  # Normalize to probabilities

    # Sample according to Zipf distribution
    keys = np.random.choice(num_keys, size=num_ops, p=weights)
    return keys.tolist()


def uniform_workload(num_keys: int, num_ops: int, seed: int = None) -> List[int]:
    """
    Generate uniformly distributed random key accesses.

    This is the worst case for LRU caches as there's no temporal locality.

    Args:
        num_keys: Total number of unique keys
        num_ops: Number of operations to generate
        seed: Random seed for reproducibility

    Returns:
        List of key IDs representing the access sequence
    """
    if seed is not None:
        np.random.seed(seed)
    return list(np.random.randint(0, num_keys, size=num_ops))


def sequential_workload(num_keys: int, num_ops: int) -> List[int]:
    """
    Generate sequential key accesses (scanning pattern).

    This is a pathological case for LRU when cache size < num_keys,
    as every access is a miss after the first pass.

    Args:
        num_keys: Total number of unique keys
        num_ops: Number of operations to generate

    Returns:
        List of key IDs representing the access sequence
    """
    return [i % num_keys for i in range(num_ops)]


def hotspot_workload(
    num_keys: int,
    num_ops: int,
    hot_ratio: float = 0.2,
    hot_access_ratio: float = 0.8,
    seed: int = None
) -> List[int]:
    """
    Generate a hotspot workload where a fraction of keys receive most accesses.

    Args:
        num_keys: Total number of unique keys
        num_ops: Number of operations to generate
        hot_ratio: Fraction of keys that are "hot" (default: 0.2 = 20%)
        hot_access_ratio: Fraction of accesses to hot keys (default: 0.8 = 80%)
        seed: Random seed for reproducibility

    Returns:
        List of key IDs representing the access sequence
    """
    if seed is not None:
        np.random.seed(seed)

    num_hot_keys = max(1, int(num_keys * hot_ratio))
    hot_keys = list(range(num_hot_keys))
    cold_keys = list(range(num_hot_keys, num_keys))

    workload = []
    for _ in range(num_ops):
        if np.random.random() < hot_access_ratio:
            workload.append(np.random.choice(hot_keys))
        else:
            if cold_keys:
                workload.append(np.random.choice(cold_keys))
            else:
                workload.append(np.random.choice(hot_keys))

    return workload


def print_workload_stats(workload: List[int], num_keys: int) -> None:
    """Print statistics about a workload's access distribution."""
    from collections import Counter

    counter = Counter(workload)
    total_accesses = len(workload)
    unique_accessed = len(counter)

    # Sort by frequency
    sorted_keys = counter.most_common()

    # Top 20% of accessed keys
    top_20_count = max(1, int(unique_accessed * 0.2))
    top_20_accesses = sum(count for _, count in sorted_keys[:top_20_count])

    print(f"Workload Statistics:")
    print(f"  Total operations: {total_accesses:,}")
    print(f"  Unique keys in workload: {unique_accessed:,} / {num_keys:,}")
    print(f"  Top 20% of accessed keys account for: {100*top_20_accesses/total_accesses:.1f}% of accesses")
    print(f"  Most accessed key: {sorted_keys[0][0]} ({sorted_keys[0][1]:,} times)")
    print(f"  Least accessed key: {sorted_keys[-1][0]} ({sorted_keys[-1][1]:,} times)")
