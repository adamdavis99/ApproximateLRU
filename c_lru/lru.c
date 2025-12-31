/*
 * LRU Cache Implementations in C
 */

#include "lru.h"

/* ============================================================
 * Utility Functions
 * ============================================================ */

uint64_t hash_string(const char *str) {
    // FNV-1a hash
    uint64_t hash = 14695981039346656037ULL;
    while (*str) {
        hash ^= (uint8_t)*str++;
        hash *= 1099511628211ULL;
    }
    return hash;
}

static char *str_dup(const char *s) {
    size_t len = strlen(s) + 1;
    char *dup = malloc(len);
    if (dup) memcpy(dup, s, len);
    return dup;
}

/* ============================================================
 * Perfect LRU Implementation
 * ============================================================ */

PerfectLRU *perfect_lru_create(size_t capacity) {
    PerfectLRU *cache = calloc(1, sizeof(PerfectLRU));
    if (!cache) return NULL;

    cache->capacity = capacity;
    cache->hash_size = capacity * 2;  // Load factor 0.5
    cache->hash_table = calloc(cache->hash_size, sizeof(PerfectLRUNode *));

    if (!cache->hash_table) {
        free(cache);
        return NULL;
    }

    return cache;
}

void perfect_lru_destroy(PerfectLRU *cache) {
    if (!cache) return;

    PerfectLRUNode *node = cache->head;
    while (node) {
        PerfectLRUNode *next = node->next;
        free(node->key);
        free(node->value);
        free(node);
        node = next;
    }

    free(cache->hash_table);
    free(cache);
}

static PerfectLRUNode *perfect_lru_find(PerfectLRU *cache, const char *key) {
    uint64_t idx = hash_string(key) % cache->hash_size;
    PerfectLRUNode *node = cache->hash_table[idx];

    while (node) {
        if (strcmp(node->key, key) == 0) {
            return node;
        }
        node = node->hash_next;
    }
    return NULL;
}

static void perfect_lru_move_to_front(PerfectLRU *cache, PerfectLRUNode *node) {
    if (node == cache->head) return;

    // Remove from current position
    if (node->prev) node->prev->next = node->next;
    if (node->next) node->next->prev = node->prev;
    if (node == cache->tail) cache->tail = node->prev;

    // Move to front
    node->prev = NULL;
    node->next = cache->head;
    if (cache->head) cache->head->prev = node;
    cache->head = node;
    if (!cache->tail) cache->tail = node;
}

static void perfect_lru_remove_from_hash(PerfectLRU *cache, PerfectLRUNode *node) {
    uint64_t idx = hash_string(node->key) % cache->hash_size;
    PerfectLRUNode **pp = &cache->hash_table[idx];

    while (*pp) {
        if (*pp == node) {
            *pp = node->hash_next;
            return;
        }
        pp = &(*pp)->hash_next;
    }
}

static void perfect_lru_evict(PerfectLRU *cache) {
    if (!cache->tail) return;

    PerfectLRUNode *victim = cache->tail;

    // Remove from DLL
    if (victim->prev) victim->prev->next = NULL;
    cache->tail = victim->prev;
    if (cache->head == victim) cache->head = NULL;

    // Remove from hash table
    perfect_lru_remove_from_hash(cache, victim);

    free(victim->key);
    free(victim->value);
    free(victim);
    cache->size--;
}

char *perfect_lru_get(PerfectLRU *cache, const char *key) {
    PerfectLRUNode *node = perfect_lru_find(cache, key);
    if (node) {
        perfect_lru_move_to_front(cache, node);
        cache->hits++;
        return node->value;
    }
    cache->misses++;
    return NULL;
}

void perfect_lru_put(PerfectLRU *cache, const char *key, const char *value) {
    PerfectLRUNode *node = perfect_lru_find(cache, key);

    if (node) {
        // Update existing
        free(node->value);
        node->value = str_dup(value);
        perfect_lru_move_to_front(cache, node);
        return;
    }

    // Evict if at capacity
    if (cache->size >= cache->capacity) {
        perfect_lru_evict(cache);
    }

    // Create new node
    node = calloc(1, sizeof(PerfectLRUNode));
    node->key = str_dup(key);
    node->value = str_dup(value);

    // Add to front of DLL
    node->next = cache->head;
    if (cache->head) cache->head->prev = node;
    cache->head = node;
    if (!cache->tail) cache->tail = node;

    // Add to hash table
    uint64_t idx = hash_string(key) % cache->hash_size;
    node->hash_next = cache->hash_table[idx];
    cache->hash_table[idx] = node;

    cache->size++;
}

size_t perfect_lru_memory_usage(PerfectLRU *cache) {
    size_t total = sizeof(PerfectLRU);
    total += cache->hash_size * sizeof(PerfectLRUNode *);  // Hash table
    total += cache->size * sizeof(PerfectLRUNode);         // Nodes
    return total;
}

/* ============================================================
 * Approximate LRU Implementation (Redis-style)
 * ============================================================ */

ApproxLRU *approx_lru_create(size_t capacity, int sample_size) {
    ApproxLRU *cache = calloc(1, sizeof(ApproxLRU));
    if (!cache) return NULL;

    cache->capacity = capacity;
    cache->sample_size = sample_size;
    cache->hash_size = capacity * 2;
    cache->hash_table = calloc(cache->hash_size, sizeof(ApproxLRUNode *));

    if (!cache->hash_table) {
        free(cache);
        return NULL;
    }

    return cache;
}

void approx_lru_destroy(ApproxLRU *cache) {
    if (!cache) return;

    for (size_t i = 0; i < cache->hash_size; i++) {
        ApproxLRUNode *node = cache->hash_table[i];
        while (node) {
            ApproxLRUNode *next = node->next;
            free(node->key);
            free(node->value);
            free(node);
            node = next;
        }
    }

    free(cache->hash_table);
    free(cache);
}

static ApproxLRUNode *approx_lru_find(ApproxLRU *cache, const char *key) {
    uint64_t idx = hash_string(key) % cache->hash_size;
    ApproxLRUNode *node = cache->hash_table[idx];

    while (node) {
        if (strcmp(node->key, key) == 0) {
            return node;
        }
        node = node->next;
    }
    return NULL;
}

static void approx_lru_evict(ApproxLRU *cache) {
    // Sample random keys and evict the one with oldest access time
    ApproxLRUNode *candidates[100];  // Max sample size
    int count = 0;
    int sample_size = cache->sample_size < 100 ? cache->sample_size : 100;

    // Collect random samples by walking hash table
    size_t start = rand() % cache->hash_size;
    for (size_t i = 0; i < cache->hash_size && count < sample_size; i++) {
        size_t idx = (start + i) % cache->hash_size;
        ApproxLRUNode *node = cache->hash_table[idx];
        while (node && count < sample_size) {
            candidates[count++] = node;
            node = node->next;
        }
    }

    if (count == 0) return;

    // Find oldest (smallest access_time)
    ApproxLRUNode *victim = candidates[0];
    for (int i = 1; i < count; i++) {
        if (candidates[i]->access_time < victim->access_time) {
            victim = candidates[i];
        }
    }

    // Remove from hash table
    uint64_t idx = hash_string(victim->key) % cache->hash_size;
    ApproxLRUNode **pp = &cache->hash_table[idx];
    while (*pp) {
        if (*pp == victim) {
            *pp = victim->next;
            break;
        }
        pp = &(*pp)->next;
    }

    free(victim->key);
    free(victim->value);
    free(victim);
    cache->size--;
}

char *approx_lru_get(ApproxLRU *cache, const char *key) {
    ApproxLRUNode *node = approx_lru_find(cache, key);
    if (node) {
        node->access_time = ++cache->clock;
        cache->hits++;
        return node->value;
    }
    cache->misses++;
    return NULL;
}

void approx_lru_put(ApproxLRU *cache, const char *key, const char *value) {
    ApproxLRUNode *node = approx_lru_find(cache, key);

    if (node) {
        free(node->value);
        node->value = str_dup(value);
        node->access_time = ++cache->clock;
        return;
    }

    // Evict if at capacity
    if (cache->size >= cache->capacity) {
        approx_lru_evict(cache);
    }

    // Create new node
    node = calloc(1, sizeof(ApproxLRUNode));
    node->key = str_dup(key);
    node->value = str_dup(value);
    node->access_time = ++cache->clock;

    // Add to hash table
    uint64_t idx = hash_string(key) % cache->hash_size;
    node->next = cache->hash_table[idx];
    cache->hash_table[idx] = node;

    cache->size++;
}

size_t approx_lru_memory_usage(ApproxLRU *cache) {
    size_t total = sizeof(ApproxLRU);
    total += cache->hash_size * sizeof(ApproxLRUNode *);  // Hash table
    total += cache->size * sizeof(ApproxLRUNode);         // Nodes
    return total;
}
