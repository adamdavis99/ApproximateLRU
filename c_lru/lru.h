/*
 * LRU Cache Implementations in C
 *
 * Demonstrates the memory difference between:
 * - Perfect LRU: Doubly-linked list + hash table
 * - Approximate LRU: Hash table + timestamp (Redis-style)
 */

#ifndef LRU_H
#define LRU_H

#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <time.h>

/* ============================================================
 * Perfect LRU - Doubly Linked List + Hash Table
 *
 * Memory per entry:
 *   - Hash table entry: key pointer (8) + value pointer (8) + next pointer (8) = 24 bytes
 *   - DLL node: prev pointer (8) + next pointer (8) + key pointer (8) = 24 bytes
 *   Total overhead: ~48 bytes per entry (excluding key/value data)
 * ============================================================ */

typedef struct PerfectLRUNode {
    char *key;
    char *value;
    struct PerfectLRUNode *prev;
    struct PerfectLRUNode *next;
    struct PerfectLRUNode *hash_next;  // For hash table chaining
} PerfectLRUNode;

typedef struct {
    PerfectLRUNode *head;        // Most recently used
    PerfectLRUNode *tail;        // Least recently used
    PerfectLRUNode **hash_table; // Hash table buckets
    size_t capacity;
    size_t size;
    size_t hash_size;
    uint64_t hits;
    uint64_t misses;
} PerfectLRU;

/* ============================================================
 * Approximate LRU - Hash Table + Timestamp (Redis-style)
 *
 * Memory per entry:
 *   - Hash table entry: key pointer (8) + value pointer (8) + next pointer (8) = 24 bytes
 *   - Timestamp: 4 bytes (32-bit, Redis uses 24-bit)
 *   Total overhead: ~28 bytes per entry (excluding key/value data)
 *
 * Savings vs Perfect LRU: No DLL pointers = ~20 bytes less per entry
 * ============================================================ */

typedef struct ApproxLRUNode {
    char *key;
    char *value;
    uint32_t access_time;         // Last access timestamp (4 bytes)
    struct ApproxLRUNode *next;   // Hash table chaining
} ApproxLRUNode;

typedef struct {
    ApproxLRUNode **hash_table;
    size_t capacity;
    size_t size;
    size_t hash_size;
    uint32_t clock;              // Logical clock
    int sample_size;             // Number of keys to sample on eviction
    uint64_t hits;
    uint64_t misses;
} ApproxLRU;

/* ============================================================
 * Function Prototypes
 * ============================================================ */

// Perfect LRU
PerfectLRU *perfect_lru_create(size_t capacity);
void perfect_lru_destroy(PerfectLRU *cache);
char *perfect_lru_get(PerfectLRU *cache, const char *key);
void perfect_lru_put(PerfectLRU *cache, const char *key, const char *value);
size_t perfect_lru_memory_usage(PerfectLRU *cache);

// Approximate LRU
ApproxLRU *approx_lru_create(size_t capacity, int sample_size);
void approx_lru_destroy(ApproxLRU *cache);
char *approx_lru_get(ApproxLRU *cache, const char *key);
void approx_lru_put(ApproxLRU *cache, const char *key, const char *value);
size_t approx_lru_memory_usage(ApproxLRU *cache);

// Utility
uint64_t hash_string(const char *str);

#endif // LRU_H
