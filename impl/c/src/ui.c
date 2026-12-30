#include "core.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <inttypes.h>

#ifdef HAVE_RAYLIB
#include "raylib.h"
#ifdef _WIN32
#include <process.h>
extern int __stdcall CloseHandle(void *hObject);
#endif

static const uint8_t DEFAULT_TARGET[6] = {7, 14, 23, 31, 42, 58};
static const uint64_t UI_SEARCH_COUNT = 100000ULL;

typedef struct {
    uint64_t start_seed;
    volatile int running;
    volatile int done;
    BenchResult result;
} BenchJob;

static BenchJob g_job = {0};

#ifdef _WIN32
static unsigned __stdcall bench_thread_fn(void *arg) {
    BenchJob *job = (BenchJob *)arg;
    job->result = sm_run_bench(job->start_seed, UI_SEARCH_COUNT, DEFAULT_TARGET);
    job->done = 1;
    job->running = 0;
    return 0;
}
#endif

static void fmt_nums(const uint8_t *arr, size_t n, char *buf, size_t cap) {
    size_t pos = 0;
    for (size_t i = 0; i < n && pos + 4 < cap; i++) {
        pos += (size_t)snprintf(buf + pos, cap - pos, i > 0 ? "  %02u" : "%02u", (unsigned)arr[i]);
    }
}

static int draw_button(Rectangle r, const char *label, int disabled) {
    Vector2 mouse = GetMousePosition();
    int hover = !disabled && CheckCollisionPointRec(mouse, r);
    Color bg = disabled ? (Color){45, 52, 64, 255}
             : hover    ? (Color){62, 130, 210, 255}
                        : (Color){44, 102, 174, 255};
    DrawRectangleRounded(r, 0.2f, 6, bg);
    int tw = MeasureText(label, 16);
    DrawText(label, (int)(r.x + (r.width - tw) / 2.0f), (int)(r.y + (r.height - 16) / 2.0f), 16, RAYWHITE);
    return hover && IsMouseButtonReleased(MOUSE_BUTTON_LEFT);
}

int sm_launch_ui(void) {
    SetTraceLogLevel(LOG_WARNING);
    InitWindow(920, 640, "SeedMoment - C (raylib 6.2)");
    SetTargetFPS(60);

    uint64_t current_seed = (uint64_t)time(NULL);
    char seed_buf[32];
    snprintf(seed_buf, sizeof(seed_buf), "%" PRIu64, current_seed);
    int seed_focused = 0;
    DrawResult draw = sm_draw_all(current_seed);
    char bench_line1[256] = "Nenhuma busca executada ainda.";
    char bench_line2[256] = "";
    char bench_line3[256] = "";

    const Color bg = {17, 20, 24, 255};
    const Color card_bg = {27, 33, 42, 255};
    const Color accent = {124, 198, 254, 255};
    const Color muted = {154, 167, 184, 255};

    while (!WindowShouldClose()) {
        if (g_job.done) {
            g_job.done = 0;
            BenchResult *b = &g_job.result;
            char best_str[64];
            fmt_nums(b->best_draw, 6, best_str, sizeof(best_str));
            snprintf(bench_line1, sizeof(bench_line1),
                "Tempo: %.2f ms | Taxa: %.0f seeds/s", b->elapsed_ms, b->seeds_per_sec);
            snprintf(bench_line2, sizeof(bench_line2),
                "Quadras (>=4): %" PRIu64 " | Quinas (>=5): %" PRIu64 " | Senas (6): %" PRIu64,
                b->hits_4, b->hits_5, b->hits_6);
            snprintf(bench_line3, sizeof(bench_line3),
                "Melhor seed: %" PRIu64 " (%u acertos) -> %s | Checksum: %016" PRIx64,
                b->best_seed, (unsigned)b->best_hits, best_str, b->checksum);
        }

        Rectangle input_rect = {115, 92, 230, 34};
        if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
            seed_focused = CheckCollisionPointRec(GetMousePosition(), input_rect);
        }
        if (seed_focused) {
            int ch = GetCharPressed();
            while (ch > 0) {
                size_t len = strlen(seed_buf);
                if (ch >= '0' && ch <= '9' && len < 20) {
                    seed_buf[len] = (char)ch;
                    seed_buf[len + 1] = '\0';
                }
                ch = GetCharPressed();
            }
            if (IsKeyPressed(KEY_BACKSPACE)) {
                size_t len = strlen(seed_buf);
                if (len > 0) seed_buf[len - 1] = '\0';
            }
            if (IsKeyPressed(KEY_ENTER)) {
                current_seed = strtoull(seed_buf, NULL, 10);
                draw = sm_draw_all(current_seed);
            }
        }

        BeginDrawing();
        ClearBackground(bg);

        DrawText("SeedMoment", 24, 18, 30, RAYWHITE);
        DrawText("Linguagem: C (C11 / zig cc) | Toolkit: raylib 6.2 (OpenGL GPU)", 24, 54, 16, muted);

        DrawText("Seed (u64):", 24, 100, 16, muted);
        DrawRectangleRounded(input_rect, 0.15f, 4, card_bg);
        DrawRectangleRoundedLinesEx(input_rect, 0.15f, 4, 2.0f, seed_focused ? accent : (Color){60, 72, 90, 255});
        DrawText(seed_buf, 125, 100, 18, RAYWHITE);

        if (draw_button((Rectangle){360, 92, 95, 34}, "Gerar", 0)) {
            current_seed = seed_buf[0] ? strtoull(seed_buf, NULL, 10) : (uint64_t)time(NULL);
            snprintf(seed_buf, sizeof(seed_buf), "%" PRIu64, current_seed);
            draw = sm_draw_all(current_seed);
        }
        if (draw_button((Rectangle){466, 92, 220, 34}, "Gerar com Agora (now)", 0)) {
            current_seed = (uint64_t)time(NULL);
            snprintf(seed_buf, sizeof(seed_buf), "%" PRIu64, current_seed);
            draw = sm_draw_all(current_seed);
        }

        char active_lbl[64];
        snprintf(active_lbl, sizeof(active_lbl), "Seed ativa: %" PRIu64, draw.seed);
        DrawText(active_lbl, 700, 101, 15, muted);

        /* 4 Game Cards */
        char buf[128];
        Rectangle c1 = {24, 148, 428, 132};
        DrawRectangleRounded(c1, 0.08f, 6, card_bg);
        DrawText("Mega-Sena (6 / 60)", 40, 162, 18, accent);
        fmt_nums(draw.mega_sena, 6, buf, sizeof(buf));
        DrawText(buf, 40, 200, 24, RAYWHITE);

        Rectangle c2 = {468, 148, 428, 132};
        DrawRectangleRounded(c2, 0.08f, 6, card_bg);
        DrawText("Dupla-Sena (6 / 50)", 484, 162, 18, accent);
        fmt_nums(draw.dupla_sena, 6, buf, sizeof(buf));
        DrawText(buf, 484, 200, 24, RAYWHITE);

        Rectangle c3 = {24, 296, 428, 142};
        DrawRectangleRounded(c3, 0.08f, 6, card_bg);
        DrawText("Dia de Sorte (7 / 30 + Mes)", 40, 310, 18, accent);
        fmt_nums(draw.dia_de_sorte, 7, buf, sizeof(buf));
        DrawText(buf, 40, 346, 22, RAYWHITE);
        char month_lbl[64];
        snprintf(month_lbl, sizeof(month_lbl), "Mes da sorte: %s", draw.lucky_month);
        DrawText(month_lbl, 40, 390, 18, muted);

        Rectangle c4 = {468, 296, 428, 142};
        DrawRectangleRounded(c4, 0.08f, 6, card_bg);
        DrawText("Lotofacil (15 / 25)", 484, 310, 18, accent);
        fmt_nums(draw.loto_facil, 8, buf, sizeof(buf));
        DrawText(buf, 484, 346, 20, RAYWHITE);
        fmt_nums(draw.loto_facil + 8, 7, buf, sizeof(buf));
        DrawText(buf, 484, 382, 20, RAYWHITE);

        /* Reverse Search Panel */
        Rectangle c5 = {24, 456, 872, 156};
        DrawRectangleRounded(c5, 0.06f, 6, card_bg);
        DrawText("Busca Reversa (100.000 seeds | alvo: 7,14,23,31,42,58)", 40, 472, 18, accent);
        if (draw_button((Rectangle){676, 466, 204, 34}, g_job.running ? "Buscando..." : "Buscar 100.000 seeds", g_job.running)) {
            g_job.start_seed = draw.seed;
            g_job.running = 1;
            g_job.done = 0;
            snprintf(bench_line1, sizeof(bench_line1), "Executando busca reversa em thread separada...");
            bench_line2[0] = '\0';
            bench_line3[0] = '\0';
#ifdef _WIN32
            uintptr_t th = _beginthreadex(NULL, 0, bench_thread_fn, &g_job, 0, NULL);
            if (th) CloseHandle((void *)th);
#else
            g_job.result = sm_run_bench(g_job.start_seed, UI_SEARCH_COUNT, DEFAULT_TARGET);
            g_job.done = 1;
            g_job.running = 0;
#endif
        }
        DrawText(bench_line1, 40, 514, 16, RAYWHITE);
        DrawText(bench_line2, 40, 540, 16, RAYWHITE);
        DrawText(bench_line3, 40, 566, 15, muted);

        EndDrawing();
    }

    CloseWindow();
    return 0;
}
#else
int sm_launch_ui(void) {
    fprintf(stderr, "raylib not found in impl/c/vendor/raylib\n");
    return 1;
}
#endif
