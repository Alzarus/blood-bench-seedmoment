#ifndef SEEDMOMENT_CORE_H
#define SEEDMOMENT_CORE_H

#include <stdint.h>
#include <stddef.h>

typedef struct {
    uint64_t state;
} SplitMix64;

typedef struct {
    uint64_t seed;
    uint8_t mega_sena[6];
    uint8_t dupla_sena[6];
    uint8_t dia_de_sorte[7];
    const char *lucky_month;
    uint8_t loto_facil[15];
} DrawResult;

typedef struct {
    uint64_t start_seed;
    uint64_t count;
    uint8_t target[6];
    uint64_t hits_4;
    uint64_t hits_5;
    uint64_t hits_6;
    uint8_t best_hits;
    uint64_t best_seed;
    uint8_t best_draw[6];
    uint64_t checksum;
    double elapsed_ms;
    double seeds_per_sec;
} BenchResult;

DrawResult sm_draw_all(uint64_t seed);
BenchResult sm_run_bench(uint64_t start_seed, uint64_t count, const uint8_t target[6]);
void sm_print_draw_json(const DrawResult *d);
void sm_print_bench_json(const BenchResult *b);

#endif
