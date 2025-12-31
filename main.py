#!/usr/bin/env python3
"""
Approximate LRU vs Perfect LRU Comparison Tool

This tool compares the performance of perfect LRU (using a doubly-linked list)
vs approximate LRU (Redis-style random sampling) cache eviction strategies.

Usage:
    python main.py --benchmark              # Run full benchmark suite
    python main.py --quick                  # Quick comparison
    python main.py --keys 50000 --sample 5  # Custom configuration
"""

import argparse
import sys

from lru_implementations import PerfectLRU, ApproximateLRU
from workload import zipf_workload, print_workload_stats
from benchmark import (
    run_single_benchmark,
    compare_hit_rates,
    measure_eviction_accuracy,
    measure_memory_scaling,
    run_full_benchmark
)
from visualize import plot_all, create_summary_figure


def run_quick_demo(args):
    """Run a quick demonstration with default parameters."""
    print("=" * 60)
    print("QUICK DEMO: Perfect LRU vs Approximate LRU")
    print("=" * 60)

    num_keys = args.keys
    num_ops = args.ops
    cache_size = args.cache_size or int(num_keys * 0.1)  # 10% of keys
    sample_size = args.sample_size

    print(f"\nConfiguration:")
    print(f"  Keys: {num_keys:,}")
    print(f"  Operations: {num_ops:,}")
    print(f"  Cache size: {cache_size:,} ({100*cache_size/num_keys:.1f}% of keys)")
    print(f"  Approximate LRU sample size: {sample_size}")

    # Generate workload
    print(f"\nGenerating Zipf workload (alpha=1.0)...")
    workload = zipf_workload(num_keys, num_ops, alpha=1.0, seed=42)
    print_workload_stats(workload, num_keys)

    # Run benchmarks
    print("\nRunning benchmarks...")
    perfect_result = run_single_benchmark(PerfectLRU, cache_size, workload)
    approx_result = run_single_benchmark(ApproximateLRU, cache_size, workload, sample_size)

    # Print results
    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)

    print(f"\n{'Metric':<25} {'Perfect LRU':>15} {'Approx LRU':>15} {'Difference':>15}")
    print("-" * 70)

    # Hit rate
    perfect_hr = perfect_result.hit_rate * 100
    approx_hr = approx_result.hit_rate * 100
    diff_hr = approx_hr - perfect_hr
    print(f"{'Hit Rate':<25} {perfect_hr:>14.2f}% {approx_hr:>14.2f}% {diff_hr:>+14.2f}%")

    # Hits
    print(f"{'Hits':<25} {perfect_result.hits:>15,} {approx_result.hits:>15,} {approx_result.hits - perfect_result.hits:>+15,}")

    # Misses
    print(f"{'Misses':<25} {perfect_result.misses:>15,} {approx_result.misses:>15,} {approx_result.misses - perfect_result.misses:>+15,}")

    # Memory
    perfect_mem = perfect_result.memory_bytes
    approx_mem = approx_result.memory_bytes
    mem_saved = (1 - approx_mem / perfect_mem) * 100
    print(f"{'Memory (bytes)':<25} {perfect_mem:>15,} {approx_mem:>15,} {mem_saved:>+14.1f}%")

    # Bytes per key
    perfect_bpk = perfect_mem / cache_size
    approx_bpk = approx_mem / cache_size
    print(f"{'Bytes per key':<25} {perfect_bpk:>15.1f} {approx_bpk:>15.1f} {approx_bpk - perfect_bpk:>+15.1f}")

    # Time
    print(f"{'Time (seconds)':<25} {perfect_result.elapsed_time:>15.3f} {approx_result.elapsed_time:>15.3f}")

    # Theoretical memory (C-like implementation)
    print(f"\n{'--- Theoretical (C-like) ---':<25}")
    perfect_theo = cache_size * 16  # 16 bytes per key for DLL pointers
    approx_theo = cache_size * 3    # 3 bytes per key for timestamp
    theo_saved = (1 - approx_theo / perfect_theo) * 100
    print(f"{'DLL overhead (bytes)':<25} {perfect_theo:>15,} {approx_theo:>15,} {theo_saved:>+14.1f}%")
    print(f"{'Bytes per key':<25} {16:>15} {3:>15} {-13:>+15}")

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"\nApproximate LRU with sample_size={sample_size}:")
    print(f"  - Achieves {100*approx_hr/perfect_hr:.1f}% of Perfect LRU's hit rate")
    print(f"\nPython memory (actual):")
    print(f"  - Uses {100*approx_mem/perfect_mem:.1f}% of Perfect LRU's memory")
    print(f"  - Saves {mem_saved:.1f}% memory overhead")
    print(f"\nC-like memory (theoretical - why Redis uses this):")
    print(f"  - Perfect LRU: 16 bytes/key (prev + next pointers)")
    print(f"  - Approx LRU:  3 bytes/key (24-bit timestamp)")
    print(f"  - Saves {theo_saved:.1f}% memory overhead per key")


def run_full(args):
    """Run the full benchmark suite with visualization."""
    results = run_full_benchmark(
        num_keys=args.keys,
        num_ops=args.ops,
        seed=args.seed
    )

    if not args.no_plot:
        print("\nGenerating visualizations...")
        plot_all(results, output_dir=args.output_dir)
        create_summary_figure(results, save_path=f"{args.output_dir}/summary.png")

    return results


def run_sample_comparison(args):
    """Compare different sample sizes."""
    print("=" * 60)
    print("SAMPLE SIZE COMPARISON")
    print("=" * 60)

    num_keys = args.keys
    cache_size = args.cache_size or int(num_keys * 0.1)
    num_ops = args.ops

    print(f"\nConfiguration:")
    print(f"  Keys: {num_keys:,}")
    print(f"  Cache size: {cache_size:,}")
    print(f"  Operations: {num_ops:,}")

    workload = zipf_workload(num_keys, num_ops, alpha=1.0, seed=42)

    # Perfect LRU baseline
    perfect = run_single_benchmark(PerfectLRU, cache_size, workload)
    perfect_hr = perfect.hit_rate * 100

    print(f"\nPerfect LRU hit rate: {perfect_hr:.2f}% (baseline)")
    print("\nApproximate LRU results:")
    print(f"{'Sample Size':>12} {'Hit Rate':>12} {'vs Perfect':>12} {'Memory':>15}")
    print("-" * 55)

    sample_sizes = [1, 2, 3, 5, 10, 15, 20, 30, 50]
    for sample_size in sample_sizes:
        result = run_single_benchmark(ApproximateLRU, cache_size, workload, sample_size)
        hr = result.hit_rate * 100
        vs_perfect = 100 * hr / perfect_hr
        print(f"{sample_size:>12} {hr:>11.2f}% {vs_perfect:>11.1f}% {result.memory_bytes:>15,}")


def main():
    parser = argparse.ArgumentParser(
        description="Compare Perfect LRU vs Approximate LRU cache eviction",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                          # Quick demo with defaults
  python main.py --benchmark              # Full benchmark suite with plots
  python main.py --keys 100000 --sample 10
  python main.py --compare-samples        # Compare different sample sizes
  python main.py --c                      # Run C implementation benchmark
  python main.py --c --compare            # Compare C vs Python implementations
        """
    )

    parser.add_argument("--keys", "-k", type=int, default=50000,
                       help="Number of unique keys (default: 50000)")
    parser.add_argument("--ops", "-o", type=int, default=200000,
                       help="Number of operations (default: 200000)")
    parser.add_argument("--cache-size", "-c", type=int, default=None,
                       help="Cache capacity (default: 10%% of keys)")
    parser.add_argument("--sample-size", "-s", type=int, default=5,
                       help="Sample size for approximate LRU (default: 5)")
    parser.add_argument("--seed", type=int, default=42,
                       help="Random seed for reproducibility (default: 42)")
    parser.add_argument("--benchmark", "-b", action="store_true",
                       help="Run full benchmark suite with plots")
    parser.add_argument("--quick", "-q", action="store_true",
                       help="Quick demonstration (same as default)")
    parser.add_argument("--compare-samples", action="store_true",
                       help="Compare different sample sizes")
    parser.add_argument("--c-benchmark", action="store_true",
                       help="Run C implementation benchmark")
    parser.add_argument("--compare-c-python", action="store_true",
                       help="Compare C vs Python implementations")
    parser.add_argument("--no-plot", action="store_true",
                       help="Skip generating plots (for --benchmark)")
    parser.add_argument("--output-dir", "-d", type=str, default="output",
                       help="Output directory for plots (default: output)")

    args = parser.parse_args()

    if args.c_benchmark:
        from c_benchmark import print_c_comparison
        cache_size = args.cache_size or int(args.keys * 0.1)
        print_c_comparison(args.keys, args.ops, cache_size, args.sample_size)
    elif args.compare_c_python:
        from c_benchmark import compare_with_python
        compare_with_python()
    elif args.benchmark:
        run_full(args)
    elif args.compare_samples:
        run_sample_comparison(args)
    else:
        run_quick_demo(args)


if __name__ == "__main__":
    main()
