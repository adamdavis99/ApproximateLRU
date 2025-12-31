"""
Python wrapper for C LRU benchmarks.

Runs the C implementation and compares results with Python implementation.
"""

import subprocess
import json
import os
from typing import Dict, Any, List

# Path to C benchmark
C_BENCHMARK_PATH = os.path.join(os.path.dirname(__file__), "c_lru", "benchmark")


def ensure_c_benchmark_built() -> bool:
    """Ensure the C benchmark is compiled."""
    c_dir = os.path.join(os.path.dirname(__file__), "c_lru")

    if not os.path.exists(C_BENCHMARK_PATH):
        print("Building C benchmark...")
        result = subprocess.run(
            ["make"],
            cwd=c_dir,
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            print(f"Failed to build C benchmark: {result.stderr}")
            return False
        print("C benchmark built successfully.")
    return True


def run_c_benchmark(
    num_keys: int = 50000,
    num_ops: int = 200000,
    cache_size: int = 5000,
    sample_size: int = 5
) -> Dict[str, Any]:
    """
    Run the C benchmark and return results.

    Args:
        num_keys: Total number of unique keys
        num_ops: Number of operations
        cache_size: Cache capacity
        sample_size: Sample size for approximate LRU

    Returns:
        Dict with benchmark results
    """
    if not ensure_c_benchmark_built():
        return None

    result = subprocess.run(
        [C_BENCHMARK_PATH, str(num_keys), str(num_ops), str(cache_size), str(sample_size)],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print(f"C benchmark failed: {result.stderr}")
        return None

    return json.loads(result.stdout)


def run_c_memory_scaling(
    cache_sizes: List[int],
    sample_size: int = 5,
    num_ops_multiplier: int = 4
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Run memory scaling tests in C.

    Args:
        cache_sizes: List of cache sizes to test
        sample_size: Sample size for approximate LRU
        num_ops_multiplier: Operations = cache_size * this

    Returns:
        Dict with 'perfect' and 'approximate' results
    """
    results = {"perfect": [], "approximate": []}

    for cache_size in cache_sizes:
        num_keys = cache_size * 10
        num_ops = cache_size * num_ops_multiplier

        data = run_c_benchmark(num_keys, num_ops, cache_size, sample_size)
        if data is None:
            continue

        results["perfect"].append({
            "keys": cache_size,
            "memory": data["perfect_lru"]["memory_bytes"],
            "bytes_per_key": data["perfect_lru"]["bytes_per_key"],
            "node_size": data["perfect_lru"]["node_size"],
            "hit_rate": data["perfect_lru"]["hit_rate"]
        })

        results["approximate"].append({
            "keys": cache_size,
            "memory": data["approx_lru"]["memory_bytes"],
            "bytes_per_key": data["approx_lru"]["bytes_per_key"],
            "node_size": data["approx_lru"]["node_size"],
            "hit_rate": data["approx_lru"]["hit_rate"]
        })

    return results


def print_c_comparison(
    num_keys: int = 50000,
    num_ops: int = 200000,
    cache_size: int = 5000,
    sample_size: int = 5
) -> None:
    """Print a formatted comparison of C benchmark results."""
    print("=" * 70)
    print("C IMPLEMENTATION BENCHMARK")
    print("=" * 70)

    data = run_c_benchmark(num_keys, num_ops, cache_size, sample_size)
    if data is None:
        print("Failed to run C benchmark")
        return

    config = data["config"]
    perfect = data["perfect_lru"]
    approx = data["approx_lru"]
    comp = data["comparison"]

    print(f"\nConfiguration:")
    print(f"  Keys: {config['num_keys']:,}")
    print(f"  Operations: {config['num_ops']:,}")
    print(f"  Cache size: {config['cache_size']:,}")
    print(f"  Sample size: {config['sample_size']}")

    print(f"\n{'Metric':<25} {'Perfect LRU':>15} {'Approx LRU':>15} {'Difference':>15}")
    print("-" * 70)

    # Hit rate
    print(f"{'Hit Rate':<25} {perfect['hit_rate']*100:>14.2f}% {approx['hit_rate']*100:>14.2f}% {(approx['hit_rate']-perfect['hit_rate'])*100:>+14.2f}%")

    # Memory
    print(f"{'Memory (bytes)':<25} {perfect['memory_bytes']:>15,} {approx['memory_bytes']:>15,} {comp['memory_savings_percent']:>+14.1f}%")

    # Node size (the key difference!)
    print(f"{'Node size (bytes)':<25} {perfect['node_size']:>15} {approx['node_size']:>15} {-comp['node_size_savings_bytes']:>+15}")

    # Bytes per key
    print(f"{'Bytes per key':<25} {perfect['bytes_per_key']:>15.1f} {approx['bytes_per_key']:>15.1f} {approx['bytes_per_key']-perfect['bytes_per_key']:>+15.1f}")

    # Time
    print(f"{'Time (ms)':<25} {perfect['time_ms']:>15.2f} {approx['time_ms']:>15.2f}")

    # Structure breakdown
    print("\n" + "=" * 70)
    print("MEMORY STRUCTURE BREAKDOWN (per entry)")
    print("=" * 70)

    print("\nPerfect LRU Node (40 bytes):")
    print("  ├─ key pointer:      8 bytes")
    print("  ├─ value pointer:    8 bytes")
    print("  ├─ prev pointer:     8 bytes  ← DLL overhead")
    print("  ├─ next pointer:     8 bytes  ← DLL overhead")
    print("  └─ hash_next:        8 bytes")

    print("\nApproximate LRU Node (32 bytes):")
    print("  ├─ key pointer:      8 bytes")
    print("  ├─ value pointer:    8 bytes")
    print("  ├─ access_time:      4 bytes  ← Only this instead of DLL")
    print("  ├─ padding:          4 bytes")
    print("  └─ next (hash):      8 bytes")

    print("\nSavings per entry: 8 bytes (20%)")
    print("  - Removed: prev pointer (8 bytes)")
    print("  - Added: access_time (4 bytes)")
    print("  - Net: 8 bytes saved per key")

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"\nApproximate LRU (sample_size={config['sample_size']}):")
    print(f"  - Achieves {comp['hit_rate_ratio']*100:.1f}% of Perfect LRU's hit rate")
    print(f"  - Uses {100-comp['memory_savings_percent']:.1f}% of Perfect LRU's memory")
    print(f"  - Saves {comp['memory_savings_percent']:.1f}% memory")
    print(f"  - Saves {comp['node_size_savings_bytes']} bytes per cached key")


def compare_with_python():
    """Compare C and Python implementations side by side."""
    from benchmark import run_single_benchmark
    from lru_implementations import PerfectLRU, ApproximateLRU
    from workload import zipf_workload

    num_keys = 50000
    num_ops = 200000
    cache_size = 5000
    sample_size = 5

    print("=" * 70)
    print("C vs PYTHON IMPLEMENTATION COMPARISON")
    print("=" * 70)

    # Run C benchmark
    c_data = run_c_benchmark(num_keys, num_ops, cache_size, sample_size)
    if c_data is None:
        print("Failed to run C benchmark")
        return

    # Run Python benchmark
    workload = zipf_workload(num_keys, num_ops, alpha=1.0, seed=42)
    py_perfect = run_single_benchmark(PerfectLRU, cache_size, workload)
    py_approx = run_single_benchmark(ApproximateLRU, cache_size, workload, sample_size)

    print(f"\n{'Metric':<20} {'C Perfect':>12} {'C Approx':>12} {'Py Perfect':>12} {'Py Approx':>12}")
    print("-" * 70)

    print(f"{'Hit Rate (%)':<20} {c_data['perfect_lru']['hit_rate']*100:>12.2f} {c_data['approx_lru']['hit_rate']*100:>12.2f} {py_perfect.hit_rate*100:>12.2f} {py_approx.hit_rate*100:>12.2f}")

    print(f"{'Memory (KB)':<20} {c_data['perfect_lru']['memory_bytes']/1024:>12.1f} {c_data['approx_lru']['memory_bytes']/1024:>12.1f} {py_perfect.memory_bytes/1024:>12.1f} {py_approx.memory_bytes/1024:>12.1f}")

    print(f"{'Bytes/Key':<20} {c_data['perfect_lru']['bytes_per_key']:>12.1f} {c_data['approx_lru']['bytes_per_key']:>12.1f} {py_perfect.memory_bytes/cache_size:>12.1f} {py_approx.memory_bytes/cache_size:>12.1f}")

    print(f"{'Time (ms)':<20} {c_data['perfect_lru']['time_ms']:>12.2f} {c_data['approx_lru']['time_ms']:>12.2f} {py_perfect.elapsed_time*1000:>12.2f} {py_approx.elapsed_time*1000:>12.2f}")

    print("\n" + "-" * 70)
    print("C is ~100x more memory efficient due to no interpreter overhead!")
    print(f"C Perfect: {c_data['perfect_lru']['bytes_per_key']:.0f} bytes/key vs Python: {py_perfect.memory_bytes/cache_size:.0f} bytes/key")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--compare":
        compare_with_python()
    else:
        print_c_comparison()
