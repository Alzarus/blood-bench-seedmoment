#include "core.h"
#include <stdio.h>
#include <string.h>
#include <inttypes.h>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
static double now_ms(void) {
    LARGE_INTEGER freq, counter;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&counter);
    return ((double)counter.QuadPart * 1000.0) / (double)freq.QuadPart;
}
#else
#include <time.h>
static double now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec * 1000.0 + (double)ts.tv_nsec / 1e6;
}
#endif

static const char *MONTHS[12] = {
    "Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
    "Jul", "Ago", "Set", "Out", "Nov", "Dez"
};

static inline uint64_t sm_next_u64(SplitMix64 *rng) {
    rng->state += 0x9E3779B97F4A7C15ULL;
    uint64_t z = rng->state;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

static inline uint64_t sm_next_bound(SplitMix64 *rng, uint64_t bound) {
    uint64_t threshold = (0ULL - bound) % bound;
    for (;;) {
        uint64_t r = sm_next_u64(rng);
        if (r >= threshold) {
            return r % bound;
        }
    }
}

static inline void sort_u8(uint8_t *arr, size_t n) {
    for (size_t i = 1; i < n; i++) {
        uint8_t key = arr[i];
        size_t j = i;
        while (j > 0 && arr[j - 1] > key) {
            arr[j] = arr[j - 1];
            j--;
        }
        arr[j] = key;
    }
}

static void draw_unique(SplitMix64 *rng, uint8_t *out, size_t count, uint64_t min_val, uint64_t max_val) {
    uint64_t span = max_val - min_val + 1ULL;
    uint64_t used = 0ULL;
    size_t idx = 0;
    while (idx < count) {
        uint64_t v = min_val + sm_next_bound(rng, span);
        uint64_t bit = 1ULL << v;
        if ((used & bit) == 0ULL) {
            used |= bit;
            out[idx++] = (uint8_t)v;
        }
    }
    sort_u8(out, count);
}

DrawResult sm_draw_all(uint64_t seed) {
    DrawResult d;
    memset(&d, 0, sizeof(d));
    d.seed = seed;
    SplitMix64 rng = { seed };
    draw_unique(&rng, d.mega_sena, 6, 1, 60);
    draw_unique(&rng, d.dupla_sena, 6, 1, 50);
    d.lucky_month = MONTHS[sm_next_bound(&rng, 12)];
    draw_unique(&rng, d.dia_de_sorte, 7, 1, 30);
    draw_unique(&rng, d.loto_facil, 15, 1, 25);
    return d;
}

BenchResult sm_run_bench(uint64_t start_seed, uint64_t count, const uint8_t target[6]) {
    double t0 = now_ms();
    uint64_t target_mask = 0ULL;
    for (int i = 0; i < 6; i++) {
        target_mask |= (1ULL << target[i]);
    }

    uint64_t checksum = 0xCBF29CE484222325ULL;
    uint64_t hits_4 = 0, hits_5 = 0, hits_6 = 0;
    uint8_t best_hits = 0;
    uint64_t best_seed = start_seed;
    uint8_t best_draw[6] = {0, 0, 0, 0, 0, 0};
    const uint64_t threshold60 = (0ULL - 60ULL) % 60ULL;

    for (uint64_t i = 0; i < count; i++) {
        uint64_t s = start_seed + i;
        SplitMix64 rng = { s };
        uint64_t used = 0ULL;
        uint8_t draw[6];
        size_t idx = 0;
        while (idx < 6) {
            uint64_t v;
            for (;;) {
                uint64_t r = sm_next_u64(&rng);
                if (r >= threshold60) {
                    v = 1ULL + (r % 60ULL);
                    break;
                }
            }
            uint64_t bit = 1ULL << v;
            if ((used & bit) == 0ULL) {
                used |= bit;
                draw[idx++] = (uint8_t)v;
            }
        }
        sort_u8(draw, 6);

        uint8_t m = (uint8_t)__builtin_popcountll(used & target_mask);
        if (m >= 4) {
            hits_4++;
            if (m >= 5) {
                hits_5++;
                if (m == 6) {
                    hits_6++;
                }
            }
        }
        if (i == 0 || m > best_hits) {
            best_hits = m;
            best_seed = s;
            memcpy(best_draw, draw, 6);
        }
        for (int k = 0; k < 6; k++) {
            checksum ^= (uint64_t)draw[k];
            checksum *= 0x100000001B3ULL;
        }
    }

    double elapsed_ms = now_ms() - t0;
    double seeds_per_sec = elapsed_ms > 0.0 ? ((double)count / (elapsed_ms / 1000.0)) : 0.0;

    BenchResult b;
    b.start_seed = start_seed;
    b.count = count;
    memcpy(b.target, target, 6);
    b.hits_4 = hits_4;
    b.hits_5 = hits_5;
    b.hits_6 = hits_6;
    b.best_hits = best_hits;
    b.best_seed = best_seed;
    memcpy(b.best_draw, best_draw, 6);
    b.checksum = checksum;
    b.elapsed_ms = elapsed_ms;
    b.seeds_per_sec = seeds_per_sec;
    return b;
}

static void print_u8_array(const uint8_t *arr, size_t n) {
    putchar('[');
    for (size_t i = 0; i < n; i++) {
        if (i > 0) putchar(',');
        printf("%u", (unsigned)arr[i]);
    }
    putchar(']');
}

void sm_print_draw_json(const DrawResult *d) {
    printf("{\"seed\":%" PRIu64 ",\"mega_sena\":", d->seed);
    print_u8_array(d->mega_sena, 6);
    printf(",\"dupla_sena\":");
    print_u8_array(d->dupla_sena, 6);
    printf(",\"dia_de_sorte\":");
    print_u8_array(d->dia_de_sorte, 7);
    printf(",\"lucky_month\":\"%s\",\"loto_facil\":", d->lucky_month);
    print_u8_array(d->loto_facil, 15);
    printf("}\n");
}

void sm_print_bench_json(const BenchResult *b) {
    printf("{\"start_seed\":%" PRIu64 ",\"count\":%" PRIu64 ",\"target\":", b->start_seed, b->count);
    print_u8_array(b->target, 6);
    printf(
        ",\"hits_4\":%" PRIu64 ",\"hits_5\":%" PRIu64 ",\"hits_6\":%" PRIu64
        ",\"best_hits\":%u,\"best_seed\":%" PRIu64 ",\"best_draw\":",
        b->hits_4, b->hits_5, b->hits_6, (unsigned)b->best_hits, b->best_seed
    );
    print_u8_array(b->best_draw, 6);
    printf(",\"checksum\":\"%016" PRIx64 "\",\"elapsed_ms\":%.3f,\"seeds_per_sec\":%.1f}\n",
        b->checksum, b->elapsed_ms, b->seeds_per_sec);
}

uint64_t sm_bench_nonce(void) {
    return 420001ULL;
}

