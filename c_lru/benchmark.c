/*
 * Benchmark for Perfect LRU vs Approximate LRU
 *
 * Outputs JSON-formatted results for Python integration.
 *
 * Usage: ./benchmark <num_keys> <num_ops> <cache_size> <sample_size>
 */

#include "lru.h"
#include <sys/time.h>
#include <math.h>

// Zipf distribution generator
static double *zipf_weights = NULL;
static size_t zipf_num_keys = 0;

void init_zipf(size_t num_keys, double alpha) {
    zipf_weights = malloc(num_keys * sizeof(double));
    zipf_num_keys = num_keys;

    double sum = 0.0;
    for (size_t i = 0; i < num_keys; i++) {
        zipf_weights[i] = 1.0 / pow((double)(i + 1), alpha);
        sum += zipf_weights[i];
    }

    // Convert to cumulative distribution
    double cumsum = 0.0;
    for (size_t i = 0; i < num_keys; i++) {
        cumsum += zipf_weights[i] / sum;
        zipf_weights[i] = cumsum;
    }
}

size_t sample_zipf() {
    double r = (double)rand() / RAND_MAX;
    for (size_t i = 0; i < zipf_num_keys; i++) {
        if (r <= zipf_weights[i]) return i;
    }
    return zipf_num_keys - 1;
}

void cleanup_zipf() {
    free(zipf_weights);
    zipf_weights = NULL;
}

double get_time_ms() {
    struct timeval tv;
    gettimeofday(&tv, NULL);
    return tv.tv_sec * 1000.0 + tv.tv_usec / 1000.0;
}

int main(int argc, char *argv[]) {
    if (argc < 5) {
        fprintf(stderr, "Usage: %s <num_keys> <num_ops> <cache_size> <sample_size>\n", argv[0]);
        return 1;
    }

    size_t num_keys = atol(argv[1]);
    size_t num_ops = atol(argv[2]);
    size_t cache_size = atol(argv[3]);
    int sample_size = atoi(argv[4]);

    srand(42);  // Fixed seed for reproducibility
    init_zipf(num_keys, 1.0);

    // Generate workload
    size_t *workload = malloc(num_ops * sizeof(size_t));
    for (size_t i = 0; i < num_ops; i++) {
        workload[i] = sample_zipf();
    }

    char key_buf[32];
    char val_buf[32];

    // ============================================================
    // Benchmark Perfect LRU
    // ============================================================
    PerfectLRU *perfect = perfect_lru_create(cache_size);

    double start = get_time_ms();
    for (size_t i = 0; i < num_ops; i++) {
        snprintf(key_buf, sizeof(key_buf), "%zu", workload[i]);
        char *val = perfect_lru_get(perfect, key_buf);
        if (!val) {
            snprintf(val_buf, sizeof(val_buf), "value_%zu", workload[i]);
            perfect_lru_put(perfect, key_buf, val_buf);
        }
    }
    double perfect_time = get_time_ms() - start;

    size_t perfect_memory = perfect_lru_memory_usage(perfect);
    size_t perfect_node_size = sizeof(PerfectLRUNode);
    uint64_t perfect_hits = perfect->hits;
    uint64_t perfect_misses = perfect->misses;
    double perfect_hit_rate = (double)perfect_hits / (perfect_hits + perfect_misses);

    perfect_lru_destroy(perfect);

    // ============================================================
    // Benchmark Approximate LRU
    // ============================================================
    srand(42);  // Reset for consistent comparison
    ApproxLRU *approx = approx_lru_create(cache_size, sample_size);

    start = get_time_ms();
    for (size_t i = 0; i < num_ops; i++) {
        snprintf(key_buf, sizeof(key_buf), "%zu", workload[i]);
        char *val = approx_lru_get(approx, key_buf);
        if (!val) {
            snprintf(val_buf, sizeof(val_buf), "value_%zu", workload[i]);
            approx_lru_put(approx, key_buf, val_buf);
        }
    }
    double approx_time = get_time_ms() - start;

    size_t approx_memory = approx_lru_memory_usage(approx);
    size_t approx_node_size = sizeof(ApproxLRUNode);
    uint64_t approx_hits = approx->hits;
    uint64_t approx_misses = approx->misses;
    double approx_hit_rate = (double)approx_hits / (approx_hits + approx_misses);

    approx_lru_destroy(approx);

    // ============================================================
    // Output JSON results
    // ============================================================
    printf("{\n");
    printf("  \"config\": {\n");
    printf("    \"num_keys\": %zu,\n", num_keys);
    printf("    \"num_ops\": %zu,\n", num_ops);
    printf("    \"cache_size\": %zu,\n", cache_size);
    printf("    \"sample_size\": %d\n", sample_size);
    printf("  },\n");
    printf("  \"perfect_lru\": {\n");
    printf("    \"hits\": %llu,\n", (unsigned long long)perfect_hits);
    printf("    \"misses\": %llu,\n", (unsigned long long)perfect_misses);
    printf("    \"hit_rate\": %.6f,\n", perfect_hit_rate);
    printf("    \"memory_bytes\": %zu,\n", perfect_memory);
    printf("    \"node_size\": %zu,\n", perfect_node_size);
    printf("    \"bytes_per_key\": %.2f,\n", (double)perfect_memory / cache_size);
    printf("    \"time_ms\": %.2f\n", perfect_time);
    printf("  },\n");
    printf("  \"approx_lru\": {\n");
    printf("    \"hits\": %llu,\n", (unsigned long long)approx_hits);
    printf("    \"misses\": %llu,\n", (unsigned long long)approx_misses);
    printf("    \"hit_rate\": %.6f,\n", approx_hit_rate);
    printf("    \"memory_bytes\": %zu,\n", approx_memory);
    printf("    \"node_size\": %zu,\n", approx_node_size);
    printf("    \"bytes_per_key\": %.2f,\n", (double)approx_memory / cache_size);
    printf("    \"time_ms\": %.2f\n", approx_time);
    printf("  },\n");
    printf("  \"comparison\": {\n");
    printf("    \"memory_savings_percent\": %.2f,\n",
           (1.0 - (double)approx_memory / perfect_memory) * 100);
    printf("    \"node_size_savings_bytes\": %zu,\n",
           perfect_node_size - approx_node_size);
    printf("    \"hit_rate_ratio\": %.4f,\n",
           approx_hit_rate / perfect_hit_rate);
    printf("    \"speedup\": %.2f\n", perfect_time / approx_time);
    printf("  }\n");
    printf("}\n");

    free(workload);
    cleanup_zipf();
    return 0;
}
