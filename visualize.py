"""
Visualization module for LRU benchmark results.

Generates plots comparing Perfect LRU vs Approximate LRU across
hit rates, sample sizes, and memory usage.
"""

import matplotlib.pyplot as plt
import numpy as np
from typing import List, Dict, Any
from collections import defaultdict

from benchmark import BenchmarkResult


def plot_hit_rate_vs_cache_size(
    results: List[BenchmarkResult],
    num_keys: int,
    save_path: str = None
) -> None:
    """
    Plot hit rate vs cache size for different cache implementations.

    Args:
        results: List of BenchmarkResult from benchmarks
        num_keys: Total number of keys (for percentage calculation)
        save_path: If provided, save figure to this path
    """
    fig, ax = plt.subplots(figsize=(10, 6))

    # Group results by cache type
    by_type = defaultdict(list)
    for r in results:
        by_type[r.cache_type].append(r)

    # Sort each group by capacity
    for cache_type in by_type:
        by_type[cache_type].sort(key=lambda r: r.capacity)

    # Color scheme
    colors = {
        "PerfectLRU": "#2ecc71",  # Green
    }
    approx_colors = plt.cm.Blues(np.linspace(0.4, 0.9, 10))

    # Plot each cache type
    for cache_type, type_results in by_type.items():
        capacities = [r.capacity for r in type_results]
        hit_rates = [r.hit_rate * 100 for r in type_results]
        cache_percentages = [c / num_keys * 100 for c in capacities]

        if cache_type == "PerfectLRU":
            ax.plot(cache_percentages, hit_rates, 'o-',
                   color=colors["PerfectLRU"], linewidth=2.5,
                   markersize=8, label=cache_type)
        else:
            # Extract sample size for color
            sample_size = type_results[0].sample_size
            color_idx = min(sample_size // 2, len(approx_colors) - 1)
            ax.plot(cache_percentages, hit_rates, 's--',
                   color=approx_colors[color_idx], linewidth=1.5,
                   markersize=6, label=cache_type)

    ax.set_xlabel("Cache Size (% of key space)", fontsize=12)
    ax.set_ylabel("Hit Rate (%)", fontsize=12)
    ax.set_title("Cache Hit Rate: Perfect LRU vs Approximate LRU", fontsize=14)
    ax.legend(loc='lower right')
    ax.grid(True, alpha=0.3)
    ax.set_xlim(0, 55)
    ax.set_ylim(0, 100)

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved: {save_path}")
    else:
        plt.show()


def plot_hit_rate_vs_sample_size(
    results: List[BenchmarkResult],
    cache_size: int = None,
    save_path: str = None
) -> None:
    """
    Plot how hit rate improves with larger sample sizes.

    Args:
        results: List of BenchmarkResult
        cache_size: If provided, only use results with this cache size
        save_path: If provided, save figure to this path
    """
    fig, ax = plt.subplots(figsize=(10, 6))

    # Filter to specific cache size if requested
    if cache_size:
        results = [r for r in results if r.capacity == cache_size]

    # Get Perfect LRU baseline
    perfect_results = [r for r in results if r.cache_type == "PerfectLRU"]
    if perfect_results:
        perfect_hit_rate = perfect_results[0].hit_rate * 100
    else:
        perfect_hit_rate = None

    # Get Approximate LRU results
    approx_results = [r for r in results if "ApproxLRU" in r.cache_type]
    approx_results.sort(key=lambda r: r.sample_size)

    sample_sizes = [r.sample_size for r in approx_results]
    hit_rates = [r.hit_rate * 100 for r in approx_results]

    # Plot approximate LRU line
    ax.plot(sample_sizes, hit_rates, 'o-', color='#3498db',
           linewidth=2, markersize=8, label='Approximate LRU')

    # Plot Perfect LRU baseline
    if perfect_hit_rate:
        ax.axhline(y=perfect_hit_rate, color='#2ecc71', linestyle='--',
                  linewidth=2, label=f'Perfect LRU ({perfect_hit_rate:.1f}%)')

    ax.set_xlabel("Sample Size (keys sampled per eviction)", fontsize=12)
    ax.set_ylabel("Hit Rate (%)", fontsize=12)
    title = "Hit Rate vs Sample Size"
    if cache_size:
        title += f" (cache={cache_size:,})"
    ax.set_title(title, fontsize=14)
    ax.legend()
    ax.grid(True, alpha=0.3)

    # Set x-axis ticks to actual sample sizes
    ax.set_xticks(sample_sizes)

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved: {save_path}")
    else:
        plt.show()


def plot_eviction_accuracy(
    accuracy_results: Dict[int, float],
    save_path: str = None
) -> None:
    """
    Plot eviction accuracy vs sample size.

    Args:
        accuracy_results: Dict mapping sample_size -> accuracy
        save_path: If provided, save figure to this path
    """
    fig, ax = plt.subplots(figsize=(10, 6))

    sample_sizes = sorted(accuracy_results.keys())
    accuracies = [accuracy_results[s] * 100 for s in sample_sizes]

    ax.bar(range(len(sample_sizes)), accuracies, color='#9b59b6', alpha=0.8)
    ax.set_xticks(range(len(sample_sizes)))
    ax.set_xticklabels(sample_sizes)

    ax.set_xlabel("Sample Size", fontsize=12)
    ax.set_ylabel("Eviction Accuracy (%)", fontsize=12)
    ax.set_title("How Often Approximate LRU Evicts the Correct Key", fontsize=14)
    ax.grid(True, alpha=0.3, axis='y')

    # Add value labels on bars
    for i, (ss, acc) in enumerate(zip(sample_sizes, accuracies)):
        ax.annotate(f'{acc:.1f}%', xy=(i, acc), ha='center', va='bottom',
                   fontsize=10)

    ax.set_ylim(0, 100)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved: {save_path}")
    else:
        plt.show()


def plot_memory_comparison(
    memory_results: Dict[str, List[Dict[str, Any]]],
    save_path: str = None
) -> None:
    """
    Plot memory usage comparison between Perfect and Approximate LRU.
    Shows both actual Python memory and theoretical C-like memory.

    Args:
        memory_results: Dict with 'perfect' and 'approximate' lists
        save_path: If provided, save figure to this path
    """
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    (ax1, ax2), (ax3, ax4) = axes

    perfect = memory_results["perfect"]
    approx = memory_results["approximate"]

    key_counts = [p["keys"] for p in perfect]
    x = np.arange(len(key_counts))
    width = 0.35

    # Row 1: Actual Python Memory
    perfect_memory = [p["memory"] / 1024 for p in perfect]  # KB
    approx_memory = [a["memory"] / 1024 for a in approx]  # KB

    ax1.bar(x - width/2, perfect_memory, width, label='Perfect LRU',
           color='#2ecc71', alpha=0.8)
    ax1.bar(x + width/2, approx_memory, width, label='Approximate LRU',
           color='#3498db', alpha=0.8)
    ax1.set_xlabel("Number of Keys")
    ax1.set_ylabel("Memory (KB)")
    ax1.set_title("Actual Python Memory Usage")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{k//1000}K" for k in key_counts])
    ax1.legend()
    ax1.grid(True, alpha=0.3, axis='y')

    perfect_per_key = [p["bytes_per_key"] for p in perfect]
    approx_per_key = [a["bytes_per_key"] for a in approx]

    ax2.bar(x - width/2, perfect_per_key, width, label='Perfect LRU',
           color='#2ecc71', alpha=0.8)
    ax2.bar(x + width/2, approx_per_key, width, label='Approximate LRU',
           color='#3498db', alpha=0.8)
    ax2.set_xlabel("Number of Keys")
    ax2.set_ylabel("Bytes per Key")
    ax2.set_title("Actual Python Memory per Key")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"{k//1000}K" for k in key_counts])
    ax2.legend()
    ax2.grid(True, alpha=0.3, axis='y')

    # Row 2: Theoretical C-like Memory (data structure overhead only)
    perfect_theo = [p.get("theoretical", p["memory"]) / 1024 for p in perfect]  # KB
    approx_theo = [a.get("theoretical", a["memory"]) / 1024 for a in approx]  # KB

    ax3.bar(x - width/2, perfect_theo, width, label='Perfect LRU (16 bytes/key)',
           color='#2ecc71', alpha=0.8)
    ax3.bar(x + width/2, approx_theo, width, label='Approximate LRU (3 bytes/key)',
           color='#3498db', alpha=0.8)
    ax3.set_xlabel("Number of Keys")
    ax3.set_ylabel("Memory (KB)")
    ax3.set_title("Theoretical Memory Overhead (C-like implementation)")
    ax3.set_xticks(x)
    ax3.set_xticklabels([f"{k//1000}K" for k in key_counts])
    ax3.legend()
    ax3.grid(True, alpha=0.3, axis='y')

    perfect_theo_per_key = [p.get("theoretical_per_key", 16) for p in perfect]
    approx_theo_per_key = [a.get("theoretical_per_key", 3) for a in approx]

    ax4.bar(x - width/2, perfect_theo_per_key, width, label='Perfect LRU',
           color='#2ecc71', alpha=0.8)
    ax4.bar(x + width/2, approx_theo_per_key, width, label='Approximate LRU',
           color='#3498db', alpha=0.8)
    ax4.set_xlabel("Number of Keys")
    ax4.set_ylabel("Bytes per Key")
    ax4.set_title("Theoretical Memory per Key (Why Redis uses Approx LRU)")
    ax4.set_xticks(x)
    ax4.set_xticklabels([f"{k//1000}K" for k in key_counts])
    ax4.legend()
    ax4.grid(True, alpha=0.3, axis='y')

    # Add annotation about savings
    savings = (1 - 3/16) * 100  # 81.25% savings
    ax4.annotate(f'{savings:.0f}% less memory\nper key', xy=(len(x)-1, 3),
                xytext=(len(x)-1.5, 10), fontsize=10,
                arrowprops=dict(arrowstyle='->', color='gray'))

    plt.suptitle("Memory Comparison: Perfect LRU vs Approximate LRU", fontsize=14, fontweight='bold')
    plt.tight_layout(rect=[0, 0, 1, 0.96])

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved: {save_path}")
    else:
        plt.show()


def plot_all(
    benchmark_results: Dict[str, Any],
    output_dir: str = "."
) -> None:
    """
    Generate all plots from benchmark results.

    Args:
        benchmark_results: Dict returned by run_full_benchmark()
        output_dir: Directory to save plots
    """
    import os
    os.makedirs(output_dir, exist_ok=True)

    config = benchmark_results["config"]
    num_keys = config["num_keys"]

    print("\nGenerating plots...")

    # 1. Hit rate vs cache size
    plot_hit_rate_vs_cache_size(
        benchmark_results["hit_rate"],
        num_keys,
        save_path=os.path.join(output_dir, "hit_rate_vs_cache_size.png")
    )

    # 2. Hit rate vs sample size (for middle cache size)
    middle_cache_size = config["cache_sizes"][len(config["cache_sizes"]) // 2]
    plot_hit_rate_vs_sample_size(
        benchmark_results["hit_rate"],
        cache_size=middle_cache_size,
        save_path=os.path.join(output_dir, "hit_rate_vs_sample_size.png")
    )

    # 3. Eviction accuracy
    plot_eviction_accuracy(
        benchmark_results["accuracy"],
        save_path=os.path.join(output_dir, "eviction_accuracy.png")
    )

    # 4. Memory comparison
    plot_memory_comparison(
        benchmark_results["memory"],
        save_path=os.path.join(output_dir, "memory_comparison.png")
    )

    print(f"\nAll plots saved to: {output_dir}/")


def create_summary_figure(
    benchmark_results: Dict[str, Any],
    save_path: str = None
) -> None:
    """
    Create a single figure summarizing all key findings.

    Args:
        benchmark_results: Dict returned by run_full_benchmark()
        save_path: If provided, save figure to this path
    """
    fig = plt.figure(figsize=(14, 10))

    config = benchmark_results["config"]
    num_keys = config["num_keys"]

    # Create 2x2 subplot grid
    ax1 = fig.add_subplot(2, 2, 1)
    ax2 = fig.add_subplot(2, 2, 2)
    ax3 = fig.add_subplot(2, 2, 3)
    ax4 = fig.add_subplot(2, 2, 4)

    # 1. Hit rate vs cache size (top left)
    results = benchmark_results["hit_rate"]
    by_type = defaultdict(list)
    for r in results:
        by_type[r.cache_type].append(r)

    colors = ["#2ecc71", "#3498db", "#9b59b6", "#e74c3c", "#f39c12"]
    for i, (cache_type, type_results) in enumerate(sorted(by_type.items())):
        type_results.sort(key=lambda r: r.capacity)
        caps = [r.capacity / num_keys * 100 for r in type_results]
        hrs = [r.hit_rate * 100 for r in type_results]
        ax1.plot(caps, hrs, 'o-', color=colors[i % len(colors)],
                label=cache_type, linewidth=1.5, markersize=5)

    ax1.set_xlabel("Cache Size (%)")
    ax1.set_ylabel("Hit Rate (%)")
    ax1.set_title("Hit Rate vs Cache Size")
    ax1.legend(fontsize=8, loc='lower right')
    ax1.grid(True, alpha=0.3)

    # 2. Hit rate vs sample size (top right)
    middle_cache = config["cache_sizes"][len(config["cache_sizes"]) // 2]
    filtered = [r for r in results if r.capacity == middle_cache]

    perfect = [r for r in filtered if r.cache_type == "PerfectLRU"]
    approx = sorted([r for r in filtered if "ApproxLRU" in r.cache_type],
                   key=lambda r: r.sample_size)

    if perfect:
        ax2.axhline(y=perfect[0].hit_rate * 100, color='#2ecc71',
                   linestyle='--', label='Perfect LRU')
    ax2.plot([r.sample_size for r in approx],
            [r.hit_rate * 100 for r in approx],
            'o-', color='#3498db', label='Approx LRU')
    ax2.set_xlabel("Sample Size")
    ax2.set_ylabel("Hit Rate (%)")
    ax2.set_title(f"Hit Rate vs Sample Size (cache={middle_cache:,})")
    ax2.legend(fontsize=8)
    ax2.grid(True, alpha=0.3)

    # 3. Eviction accuracy (bottom left)
    acc = benchmark_results["accuracy"]
    sizes = sorted(acc.keys())
    vals = [acc[s] * 100 for s in sizes]
    ax3.bar(range(len(sizes)), vals, color='#9b59b6', alpha=0.8)
    ax3.set_xticks(range(len(sizes)))
    ax3.set_xticklabels(sizes)
    ax3.set_xlabel("Sample Size")
    ax3.set_ylabel("Accuracy (%)")
    ax3.set_title("Eviction Accuracy")
    ax3.grid(True, alpha=0.3, axis='y')

    # 4. Memory per key (bottom right)
    mem = benchmark_results["memory"]
    perfect_bpk = [p["bytes_per_key"] for p in mem["perfect"]]
    approx_bpk = [a["bytes_per_key"] for a in mem["approximate"]]
    keys = [p["keys"] for p in mem["perfect"]]

    x = np.arange(len(keys))
    width = 0.35
    ax4.bar(x - width/2, perfect_bpk, width, label='Perfect LRU', color='#2ecc71')
    ax4.bar(x + width/2, approx_bpk, width, label='Approx LRU', color='#3498db')
    ax4.set_xticks(x)
    ax4.set_xticklabels([f"{k//1000}K" for k in keys])
    ax4.set_xlabel("Number of Keys")
    ax4.set_ylabel("Bytes per Key")
    ax4.set_title("Memory Overhead")
    ax4.legend(fontsize=8)
    ax4.grid(True, alpha=0.3, axis='y')

    plt.suptitle("Perfect LRU vs Approximate LRU: Comprehensive Comparison",
                fontsize=14, fontweight='bold')
    plt.tight_layout(rect=[0, 0, 1, 0.96])

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved: {save_path}")
    else:
        plt.show()
