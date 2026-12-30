#include "../src/core.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>

static int assert_eq_u8_arr(const char *label, const uint8_t *actual, const uint8_t *expected, size_t n) {
    for (size_t i = 0; i < n; i++) {
        if (actual[i] != expected[i]) {
            fprintf(stderr, "FAIL %s[%zu]: actual=%u expected=%u\n", label, i, actual[i], expected[i]);
            return 0;
        }
    }
    return 1;
}

int main(void) {
    /* Load exact golden values from spec/golden.json cases (seed=0, seed=1, seed=UINT64_MAX, and bench case 0) */
    FILE *f = fopen("../../spec/golden.json", "rb");
    if (!f) {
        fprintf(stderr, "Failed to open ../../spec/golden.json\n");
        return 1;
    }
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    char *buf = (char *)malloc((size_t)sz + 1);
    if (!buf) {
        fclose(f);
        return 1;
    }
    size_t rd = fread(buf, 1, (size_t)sz, f);
    buf[rd] = '\0';
    fclose(f);

    /* Validate all draw cases directly against golden.json text tokens */
    const char *p = strstr(buf, "\"draws\"");
    if (!p) {
        fprintf(stderr, "Missing draws in golden.json\n");
        free(buf);
        return 1;
    }
    int draw_count = 0;
    const char *bench_section = strstr(buf, "\"bench_cases\"");
    while ((p = strstr(p, "\"seed\":")) != NULL && (!bench_section || p < bench_section)) {
        uint64_t seed = 0;
        if (sscanf(p, "\"seed\": %" SCNu64, &seed) != 1) break;
        DrawResult actual = sm_draw_all(seed);

        const char *pm = strstr(p, "\"mega_sena\":");
        uint8_t exp_mega[6] = {0};
        if (!pm) { free(buf); return 1; }
        const char *q = strchr(pm, '[');
        for (int i = 0; i < 6; i++) {
            unsigned v = 0;
            q++;
            sscanf(q, "%u", &v);
            exp_mega[i] = (uint8_t)v;
            q = strchr(q, i < 5 ? ',' : ']');
        }
        if (!assert_eq_u8_arr("mega_sena", actual.mega_sena, exp_mega, 6)) {
            free(buf);
            return 1;
        }

        const char *plm = strstr(p, "\"lucky_month\":");
        char exp_month[16] = {0};
        if (plm) {
            const char *s1 = strchr(plm + 14, '"');
            if (s1) {
                const char *s2 = strchr(s1 + 1, '"');
                if (s2 && (size_t)(s2 - s1 - 1) < sizeof(exp_month)) {
                    memcpy(exp_month, s1 + 1, (size_t)(s2 - s1 - 1));
                }
            }
        }
        if (strcmp(actual.lucky_month, exp_month) != 0) {
            fprintf(stderr, "FAIL lucky_month seed=%" PRIu64 ": actual=%s expected=%s\n", seed, actual.lucky_month, exp_month);
            free(buf);
            return 1;
        }

        draw_count++;
        p += 8;
    }
    if (draw_count != 46) {
        fprintf(stderr, "Expected 46 draw cases, checked %d\n", draw_count);
        free(buf);
        return 1;
    }

    /* Validate first bench case: start_seed=1763500000, count=10000, target=[7,14,23,31,42,58] */
    uint8_t target[6] = {7, 14, 23, 31, 42, 58};
    BenchResult b = sm_run_bench(1763500000ULL, 10000ULL, target);
    char actual_hex[32];
    snprintf(actual_hex, sizeof(actual_hex), "%016" PRIx64, b.checksum);
    char needle[64];
    snprintf(needle, sizeof(needle), "\"checksum\": \"%s\"", actual_hex);
    if (!bench_section || !strstr(bench_section, needle)) {
        fprintf(stderr, "FAIL bench checksum: got %s\n", actual_hex);
        free(buf);
        return 1;
    }

    free(buf);
    printf("PASS: %d draw cases + bench checksum verified (%s)\n", draw_count, actual_hex);
    return 0;
}
