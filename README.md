# Approximate LRU vs Perfect LRU

Compare Redis-style approximate LRU cache eviction against perfect LRU.

## Quick Start

```bash
pip install -r requirements.txt
python main.py                    # Quick demo
python main.py --compare-samples  # See impact of sample size
python main.py --benchmark        # Full suite with plots
```

## C Implementation

```bash
cd c_lru && make
python main.py --c-benchmark      # Run C benchmark
python main.py --compare-c-python # Compare C vs Python
```

## How It Works

**Perfect LRU**: Doubly-linked list + hash table. Exact eviction order, but needs prev/next pointers per entry.

**Approximate LRU**: Hash table + timestamp. On eviction, samples N random keys and evicts the oldest. No linked list needed.

## Key Results

| Sample Size | Hit Rate vs Perfect | Memory Savings (C) |
|-------------|--------------------|--------------------|
| 1           | ~95%               | 14%                |
| 5 (default) | ~99%               | 14%                |
| 10          | ~99.5%             | 14%                |

## Memory Structure (C)

```
Perfect LRU Node: 40 bytes     Approx LRU Node: 32 bytes
├─ key*:     8                 ├─ key*:        8
├─ value*:   8                 ├─ value*:      8
├─ prev*:    8  ← DLL          ├─ timestamp:   4  ← Just this
├─ next*:    8  ← DLL          ├─ padding:     4
└─ hash*:    8                 └─ hash*:       8
```

## Output

Plots saved to `output/`:
- `hit_rate_vs_cache_size.png`
- `hit_rate_vs_sample_size.png`
- `memory_comparison.png`
- `summary.png`
