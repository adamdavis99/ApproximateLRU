"""
Benchmark module for comparing Perfect LRU vs Approximate LRU.

Runs experiments measuring hit rate, eviction accuracy, and memory usage.
"""

import time
from typing import List, Dict, Any, Type
from dataclasses import dataclass

from lru_implementations import PerfectLRU, ApproximateLRU
from workload import zipf_workload


@dataclass
class BenchmarkResult:
    """Results from a single benchmark run."""
    cache_type: str
    capacity: int
    sample_size: int  # Only relevant for ApproximateLRU
    hits: int
    misses: int
    hit_rate: float
    memory_bytes: int
    elapsed_time: float


def run_single_benchmark(
    cache_class: Type,
    capacity: int,
    workload: List[int],
    sample_size: int = 5
) -> BenchmarkResult:
    """
    Run a benchmark with a specific cache configuration.

    Args:
        cache_class: PerfectLRU or ApproximateLRU
        capacity: Maximum cache size
        workload: List of key IDs to access
        sample_size: For ApproximateLRU, number of keys to sample on eviction

    Returns:
        BenchmarkResult with all metrics
    """
    # Create cache instance
    if cache_class == ApproximateLRU:
        cache = cache_class(capacity, sample_size=sample_size)
        cache_type = f"ApproxLRU(sample={sample_size})"
    else:
        cache = cache_class(capacity)
        cache_type = "PerfectLRU"

    start_time = time.perf_counter()

    # Run workload
    for key_id in workload:
        key = str(key_id)
        value = cache.get(key)
        if value is None:
            # Cache miss - insert the key
            cache.put(key, f"value_{key_id}")

    elapsed_time = time.perf_counter() - start_time

    return BenchmarkResult(
        cache_type=cache_type,
        capacity=capacity,
        sample_size=sample_size if cache_class == ApproximateLRU else 0,
        hits=cache.hits,
        misses=cache.misses,
        hit_rate=cache.hit_rate(),
        memory_bytes=cache.memory_usage(),
        elapsed_time=elapsed_time
    )


def compare_hit_rates(
    num_keys: int,
    num_ops: int,
    cache_sizes: List[int],
    sample_sizes: List[int],
    zipf_alpha: float = 1.0,
    seed: int = 42
) -> List[BenchmarkResult]:
    """
    Compare hit rates across different cache sizes and sample sizes.

    Args:
        num_keys: Total number of unique keys
        num_ops: Number of operations in workload
        cache_sizes: List of cache capacities to test
        sample_sizes: List of sample sizes to test for ApproximateLRU
        zipf_alpha: Zipf distribution parameter
        seed: Random seed for reproducibility

    Returns:
        List of BenchmarkResult for all configurations
    """
    print(f"Generating Zipf workload: {num_keys:,} keys, {num_ops:,} ops, alpha={zipf_alpha}")
    workload = zipf_workload(num_keys, num_ops, alpha=zipf_alpha, seed=seed)

    results = []

    for capacity in cache_sizes:
        print(f"\nTesting cache capacity: {capacity:,}")

        # Perfect LRU
        result = run_single_benchmark(PerfectLRU, capacity, workload)
        results.append(result)
        print(f"  PerfectLRU: hit_rate={result.hit_rate:.4f}, memory={result.memory_bytes:,} bytes")

        # Approximate LRU with different sample sizes
        for sample_size in sample_sizes:
            result = run_single_benchmark(ApproximateLRU, capacity, workload, sample_size)
            results.append(result)
            print(f"  ApproxLRU(sample={sample_size}): hit_rate={result.hit_rate:.4f}, memory={result.memory_bytes:,} bytes")

    return results


def measure_eviction_accuracy(
    num_keys: int = 10000,
    cache_size: int = 1000,
    num_evictions: int = 5000,
    sample_sizes: List[int] = None,
    seed: int = 42
) -> Dict[int, float]:
    """
    Measure how often ApproximateLRU evicts the same key as PerfectLRU.

    This directly measures the "accuracy" of the approximation.

    Args:
        num_keys: Total key space
        cache_size: Cache capacity
        num_evictions: Number of evictions to measure
        sample_sizes: List of sample sizes to test
        seed: Random seed

    Returns:
        Dict mapping sample_size -> accuracy (0.0 to 1.0)
    """
    if sample_sizes is None:
        sample_sizes = [1, 3, 5, 10, 20]

    # Generate workload that causes evictions
    workload = zipf_workload(num_keys, cache_size + num_evictions, alpha=1.0, seed=seed)

    results = {}

    for sample_size in sample_sizes:
        perfect = PerfectLRU(cache_size)
        approx = ApproximateLRU(cache_size, sample_size=sample_size)

        matches = 0
        eviction_count = 0

        for key_id in workload:
            key = str(key_id)

            # Simulate get (updates access time)
            perfect.get(key)
            approx.get(key)

            # If not in cache, insert (may cause eviction)
            if key not in perfect:
                perfect_evicted = perfect.put(key, f"value_{key_id}")
                approx_evicted = approx.put(key, f"value_{key_id}")

                if perfect_evicted is not None:
                    eviction_count += 1
                    if perfect_evicted == approx_evicted:
                        matches += 1

        accuracy = matches / eviction_count if eviction_count > 0 else 0.0
        results[sample_size] = accuracy
        print(f"Sample size {sample_size}: {accuracy:.2%} eviction accuracy ({matches}/{eviction_count})")

    return results


def measure_memory_scaling(
    key_counts: List[int],
    sample_size: int = 5
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Measure memory usage at different scales.

    Args:
        key_counts: List of key counts to test
        sample_size: Sample size for ApproximateLRU

    Returns:
        Dict with 'perfect' and 'approximate' lists of {keys, memory, theoretical} dicts
    """
    results = {"perfect": [], "approximate": []}

    print("\nActual Python Memory (includes interpreter overhead):")
    for num_keys in key_counts:
        # Fill caches to capacity
        perfect = PerfectLRU(num_keys)
        approx = ApproximateLRU(num_keys, sample_size=sample_size)

        for i in range(num_keys):
            key = str(i)
            perfect.put(key, f"value_{i}")
            approx.put(key, f"value_{i}")

        results["perfect"].append({
            "keys": num_keys,
            "memory": perfect.memory_usage(),
            "bytes_per_key": perfect.memory_usage() / num_keys,
            "theoretical": perfect.theoretical_memory_overhead(),
            "theoretical_per_key": perfect.theoretical_memory_overhead() / num_keys
        })
        results["approximate"].append({
            "keys": num_keys,
            "memory": approx.memory_usage(),
            "bytes_per_key": approx.memory_usage() / num_keys,
            "theoretical": approx.theoretical_memory_overhead(),
            "theoretical_per_key": approx.theoretical_memory_overhead() / num_keys
        })

        print(f"Keys: {num_keys:,}")
        print(f"  PerfectLRU: {perfect.memory_usage():,} bytes ({perfect.memory_usage()/num_keys:.1f} bytes/key)")
        print(f"  ApproxLRU:  {approx.memory_usage():,} bytes ({approx.memory_usage()/num_keys:.1f} bytes/key)")

    print("\nTheoretical Memory Overhead (C-like, per-key data structure cost):")
    for i, num_keys in enumerate(key_counts):
        perf_theo = results["perfect"][i]["theoretical"]
        approx_theo = results["approximate"][i]["theoretical"]
        savings = (1 - approx_theo / perf_theo) * 100
        print(f"Keys: {num_keys:,}")
        print(f"  PerfectLRU: {perf_theo:,} bytes ({perf_theo/num_keys:.1f} bytes/key) - DLL pointers")
        print(f"  ApproxLRU:  {approx_theo:,} bytes ({approx_theo/num_keys:.1f} bytes/key) - timestamps only")
        print(f"  Savings:    {savings:.1f}%")

    return results


def run_full_benchmark(
    num_keys: int = 50000,
    num_ops: int = 200000,
    seed: int = 42
) -> Dict[str, Any]:
    """
    Run a comprehensive benchmark suite.

    Args:
        num_keys: Total number of unique keys
        num_ops: Number of operations
        seed: Random seed

    Returns:
        Dict with all benchmark results
    """
    print("=" * 60)
    print("FULL BENCHMARK SUITE")
    print("=" * 60)

    # Cache sizes as percentages of key space
    cache_percentages = [5, 10, 20, 30, 50]
    cache_sizes = [int(num_keys * p / 100) for p in cache_percentages]
    sample_sizes = [1, 3, 5, 10, 20]

    print("\n1. Hit Rate Comparison")
    print("-" * 40)
    hit_rate_results = compare_hit_rates(
        num_keys, num_ops, cache_sizes, sample_sizes, seed=seed
    )

    print("\n2. Eviction Accuracy")
    print("-" * 40)
    accuracy_results = measure_eviction_accuracy(
        num_keys=10000,
        cache_size=1000,
        num_evictions=5000,
        sample_sizes=sample_sizes,
        seed=seed
    )

    print("\n3. Memory Scaling")
    print("-" * 40)
    memory_results = measure_memory_scaling(
        key_counts=[1000, 5000, 10000, 50000, 100000]
    )

    return {
        "hit_rate": hit_rate_results,
        "accuracy": accuracy_results,
        "memory": memory_results,
        "config": {
            "num_keys": num_keys,
            "num_ops": num_ops,
            "cache_sizes": cache_sizes,
            "sample_sizes": sample_sizes
        }
    }


if __name__ == "__main__":
    results = run_full_benchmark()
    print("\nBenchmark complete!")
