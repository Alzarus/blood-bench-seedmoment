#include "core.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <errno.h>

extern int sm_launch_ui(void);

static int parse_u64(const char *s, uint64_t *out) {
    if (!s || !*s || s[0] == '-') return 0;
    errno = 0;
    char *end = NULL;
    unsigned long long val = strtoull(s, &end, 10);
    if (errno != 0 || !end || *end != '\0') return 0;
    *out = (uint64_t)val;
    return 1;
}

static int parse_target(const char *s, uint8_t out[6]) {
    uint64_t mask = 0;
    const char *p = s;
    for (int i = 0; i < 6; i++) {
        char *end = NULL;
        unsigned long val = strtoul(p, &end, 10);
        if (end == p || val < 1 || val > 60) return 0;
        if (mask & (1ULL << val)) return 0;
        mask |= (1ULL << val);
        out[i] = (uint8_t)val;
        if (i < 5) {
            if (*end != ',') return 0;
            p = end + 1;
        } else {
            if (*end != '\0') return 0;
        }
    }
    return 1;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage: seedmoment <draw|bench|ui> [options]\n");
        return 2;
    }

    if (strcmp(argv[1], "draw") == 0) {
        int has_seed = 0, use_now = 0;
        uint64_t seed = 0;
        for (int i = 2; i < argc; i++) {
            if (strcmp(argv[i], "--seed") == 0 && i + 1 < argc) {
                if (!parse_u64(argv[++i], &seed)) {
                    fprintf(stderr, "Invalid --seed\n");
                    return 2;
                }
                has_seed = 1;
            } else if (strcmp(argv[i], "--now") == 0) {
                use_now = 1;
            } else {
                fprintf(stderr, "Unknown flag: %s\n", argv[i]);
                return 2;
            }
        }
        if (use_now) {
            seed = (uint64_t)time(NULL);
        } else if (!has_seed) {
            fprintf(stderr, "Expected --seed <u64> or --now\n");
            return 2;
        }
        DrawResult d = sm_draw_all(seed);
        sm_print_draw_json(&d);
        return 0;
    }

    if (strcmp(argv[1], "bench") == 0) {
        int has_start = 0, has_count = 0;
        uint64_t start_seed = 0, count = 0;
        uint8_t target[6] = {7, 14, 23, 31, 42, 58};
        for (int i = 2; i < argc; i++) {
            if (strcmp(argv[i], "--start-seed") == 0 && i + 1 < argc) {
                if (!parse_u64(argv[++i], &start_seed)) return 2;
                has_start = 1;
            } else if (strcmp(argv[i], "--count") == 0 && i + 1 < argc) {
                if (!parse_u64(argv[++i], &count)) return 2;
                has_count = 1;
            } else if (strcmp(argv[i], "--target") == 0 && i + 1 < argc) {
                if (!parse_target(argv[++i], target)) {
                    fprintf(stderr, "Invalid --target\n");
                    return 2;
                }
            } else {
                fprintf(stderr, "Unknown flag: %s\n", argv[i]);
                return 2;
            }
        }
        if (!has_start || !has_count) {
            fprintf(stderr, "Expected --start-seed and --count\n");
            return 2;
        }
        BenchResult b = sm_run_bench(start_seed, count, target);
        sm_print_bench_json(&b);
        return 0;
    }

    if (strcmp(argv[1], "ui") == 0) {
        return sm_launch_ui();
    }

    fprintf(stderr, "Unknown subcommand: %s\n", argv[1]);
    return 2;
}
