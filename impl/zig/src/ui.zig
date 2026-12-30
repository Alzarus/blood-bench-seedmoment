const std = @import("std");
const core = @import("core");

const Color = extern struct { r: u8, g: u8, b: u8, a: u8 };
const Vector2 = extern struct { x: f32, y: f32 };
const Rectangle = extern struct { x: f32, y: f32, width: f32, height: f32 };

const RAYWHITE = Color{ .r = 245, .g = 245, .b = 245, .a = 255 };
const LOG_WARNING: c_int = 4;
const MOUSE_BUTTON_LEFT: c_int = 0;
const KEY_ENTER: c_int = 257;
const KEY_BACKSPACE: c_int = 259;

extern "c" fn SetTraceLogLevel(logLevel: c_int) void;
extern "c" fn InitWindow(width: c_int, height: c_int, title: [*:0]const u8) void;
extern "c" fn CloseWindow() void;
extern "c" fn WindowShouldClose() bool;
extern "c" fn SetTargetFPS(fps: c_int) void;
extern "c" fn BeginDrawing() void;
extern "c" fn EndDrawing() void;
extern "c" fn ClearBackground(color: Color) void;
extern "c" fn DrawText(text: [*:0]const u8, posX: c_int, posY: c_int, fontSize: c_int, color: Color) void;
extern "c" fn MeasureText(text: [*:0]const u8, fontSize: c_int) c_int;
extern "c" fn DrawRectangleRounded(rec: Rectangle, roundness: f32, segments: c_int, color: Color) void;
extern "c" fn DrawRectangleRoundedLinesEx(rec: Rectangle, roundness: f32, segments: c_int, lineThick: f32, color: Color) void;
extern "c" fn GetMousePosition() Vector2;
extern "c" fn CheckCollisionPointRec(point: Vector2, rec: Rectangle) bool;
extern "c" fn IsMouseButtonPressed(button: c_int) bool;
extern "c" fn IsMouseButtonReleased(button: c_int) bool;
extern "c" fn GetCharPressed() c_int;
extern "c" fn IsKeyPressed(key: c_int) bool;

const DEFAULT_TARGET = [6]u8{ 7, 14, 23, 31, 42, 58 };
const UI_SEARCH_COUNT: u64 = 100_000;

fn nowUnixSecs(io: std.Io) u64 {
    const ns = std.Io.Clock.real.now(io).nanoseconds;
    return if (ns <= 0) 0 else @intCast(@divTrunc(ns, 1_000_000_000));
}

fn fmtZ(buf: []u8, comptime fmt: []const u8, args: anytype) [:0]const u8 {
    const s = std.fmt.bufPrint(buf[0 .. buf.len - 1], fmt, args) catch "";
    buf[s.len] = 0;
    return buf[0..s.len :0];
}

fn fmtNumsZ(nums: []const u8, buf: []u8) [:0]const u8 {
    var pos: usize = 0;
    for (nums, 0..) |n, idx| {
        const piece = if (idx > 0)
            std.fmt.bufPrint(buf[pos .. buf.len - 1], "  {d:0>2}", .{n}) catch break
        else
            std.fmt.bufPrint(buf[pos .. buf.len - 1], "{d:0>2}", .{n}) catch break;
        pos += piece.len;
    }
    buf[pos] = 0;
    return buf[0..pos :0];
}

fn drawButton(r: Rectangle, label: [:0]const u8, disabled: bool) bool {
    const mouse = GetMousePosition();
    const hover = !disabled and CheckCollisionPointRec(mouse, r);
    const bg: Color = if (disabled)
        .{ .r = 45, .g = 52, .b = 64, .a = 255 }
    else if (hover)
        .{ .r = 62, .g = 130, .b = 210, .a = 255 }
    else
        .{ .r = 44, .g = 102, .b = 174, .a = 255 };
    DrawRectangleRounded(r, 0.2, 6, bg);
    const tw = MeasureText(label.ptr, 16);
    const tx: c_int = @intFromFloat(r.x + (r.width - @as(f32, @floatFromInt(tw))) / 2.0);
    const ty: c_int = @intFromFloat(r.y + (r.height - 16.0) / 2.0);
    DrawText(label.ptr, tx, ty, 16, RAYWHITE);
    return hover and IsMouseButtonReleased(MOUSE_BUTTON_LEFT);
}

pub fn launchUi(io: std.Io) void {
    SetTraceLogLevel(LOG_WARNING);
    InitWindow(920, 640, "SeedMoment - Zig (raylib 6.2)");
    defer CloseWindow();
    SetTargetFPS(60);

    var current_seed = nowUnixSecs(io);
    var seed_buf: [32]u8 = @splat(0);
    var seed_len: usize = fmtZ(&seed_buf, "{d}", .{current_seed}).len;
    var seed_focused = false;
    var draw = core.drawAll(current_seed);

    var bench_l1_buf: [256]u8 = @splat(0);
    var bench_l2_buf: [256]u8 = @splat(0);
    var bench_l3_buf: [256]u8 = @splat(0);
    _ = fmtZ(&bench_l1_buf, "Nenhuma busca executada ainda.", .{});

    const bg = Color{ .r = 17, .g = 20, .b = 24, .a = 255 };
    const card_bg = Color{ .r = 27, .g = 33, .b = 42, .a = 255 };
    const accent = Color{ .r = 124, .g = 198, .b = 254, .a = 255 };
    const muted = Color{ .r = 154, .g = 167, .b = 184, .a = 255 };

    while (!WindowShouldClose()) {
        const input_rect = Rectangle{ .x = 115, .y = 92, .width = 230, .height = 34 };
        if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
            seed_focused = CheckCollisionPointRec(GetMousePosition(), input_rect);
        }
        if (seed_focused) {
            var ch = GetCharPressed();
            while (ch > 0) : (ch = GetCharPressed()) {
                if (ch >= '0' and ch <= '9' and seed_len < 20) {
                    seed_buf[seed_len] = @intCast(ch);
                    seed_len += 1;
                    seed_buf[seed_len] = 0;
                }
            }
            if (IsKeyPressed(KEY_BACKSPACE) and seed_len > 0) {
                seed_len -= 1;
                seed_buf[seed_len] = 0;
            }
            if (IsKeyPressed(KEY_ENTER)) {
                current_seed = std.fmt.parseInt(u64, seed_buf[0..seed_len], 10) catch nowUnixSecs(io);
                draw = core.drawAll(current_seed);
            }
        }

        BeginDrawing();
        ClearBackground(bg);

        DrawText("SeedMoment", 24, 18, 30, RAYWHITE);
        DrawText("Linguagem: Zig 0.17.1 | Toolkit: raylib 6.2 (OpenGL GPU)", 24, 54, 16, muted);

        DrawText("Seed (u64):", 24, 100, 16, muted);
        DrawRectangleRounded(input_rect, 0.15, 4, card_bg);
        DrawRectangleRoundedLinesEx(input_rect, 0.15, 4, 2.0, if (seed_focused) accent else Color{ .r = 60, .g = 72, .b = 90, .a = 255 });
        DrawText(@ptrCast(&seed_buf), 125, 100, 18, RAYWHITE);

        if (drawButton(.{ .x = 360, .y = 92, .width = 95, .height = 34 }, "Gerar", false)) {
            current_seed = std.fmt.parseInt(u64, seed_buf[0..seed_len], 10) catch nowUnixSecs(io);
            seed_len = fmtZ(&seed_buf, "{d}", .{current_seed}).len;
            draw = core.drawAll(current_seed);
        }
        if (drawButton(.{ .x = 466, .y = 92, .width = 220, .height = 34 }, "Gerar com Agora (now)", false)) {
            current_seed = nowUnixSecs(io);
            seed_len = fmtZ(&seed_buf, "{d}", .{current_seed}).len;
            draw = core.drawAll(current_seed);
        }

        var active_buf: [64]u8 = @splat(0);
        const active_z = fmtZ(&active_buf, "Seed ativa: {d}", .{draw.seed});
        DrawText(active_z.ptr, 700, 101, 15, muted);

        var num_buf: [128]u8 = undefined;
        DrawRectangleRounded(.{ .x = 24, .y = 148, .width = 428, .height = 132 }, 0.08, 6, card_bg);
        DrawText("Mega-Sena (6 / 60)", 40, 162, 18, accent);
        DrawText(fmtNumsZ(&draw.mega_sena, &num_buf).ptr, 40, 200, 24, RAYWHITE);

        DrawRectangleRounded(.{ .x = 468, .y = 148, .width = 428, .height = 132 }, 0.08, 6, card_bg);
        DrawText("Dupla-Sena (6 / 50)", 484, 162, 18, accent);
        DrawText(fmtNumsZ(&draw.dupla_sena, &num_buf).ptr, 484, 200, 24, RAYWHITE);

        DrawRectangleRounded(.{ .x = 24, .y = 296, .width = 428, .height = 142 }, 0.08, 6, card_bg);
        DrawText("Dia de Sorte (7 / 30 + Mes)", 40, 310, 18, accent);
        DrawText(fmtNumsZ(&draw.dia_de_sorte, &num_buf).ptr, 40, 346, 22, RAYWHITE);
        var month_buf: [64]u8 = @splat(0);
        const month_z = fmtZ(&month_buf, "Mes da sorte: {s}", .{draw.lucky_month});
        DrawText(month_z.ptr, 40, 390, 18, muted);

        DrawRectangleRounded(.{ .x = 468, .y = 296, .width = 428, .height = 142 }, 0.08, 6, card_bg);
        DrawText("Lotofacil (15 / 25)", 484, 310, 18, accent);
        DrawText(fmtNumsZ(draw.loto_facil[0..8], &num_buf).ptr, 484, 346, 20, RAYWHITE);
        DrawText(fmtNumsZ(draw.loto_facil[8..15], &num_buf).ptr, 484, 382, 20, RAYWHITE);

        DrawRectangleRounded(.{ .x = 24, .y = 456, .width = 872, .height = 156 }, 0.06, 6, card_bg);
        DrawText("Busca Reversa (100.000 seeds | alvo: 7,14,23,31,42,58)", 40, 472, 18, accent);
        if (drawButton(.{ .x = 676, .y = 466, .width = 204, .height = 34 }, "Buscar 100.000 seeds", false)) {
            const t0 = std.Io.Clock.awake.now(io);
            var b = core.runBenchCore(draw.seed, UI_SEARCH_COUNT, DEFAULT_TARGET);
            const dt_ns = t0.durationTo(std.Io.Clock.awake.now(io)).nanoseconds;
            b.elapsed_ms = @as(f64, @floatFromInt(dt_ns)) / 1_000_000.0;
            b.seeds_per_sec = if (b.elapsed_ms > 0.0) @as(f64, @floatFromInt(b.count)) / (b.elapsed_ms / 1000.0) else 0.0;
            var best_buf: [64]u8 = undefined;
            const best_z = fmtNumsZ(&b.best_draw, &best_buf);
            _ = fmtZ(&bench_l1_buf, "Tempo: {d:.2} ms | Taxa: {d:.0} seeds/s", .{ b.elapsed_ms, b.seeds_per_sec });
            _ = fmtZ(&bench_l2_buf, "Quadras (>=4): {d} | Quinas (>=5): {d} | Senas (6): {d}", .{ b.hits_4, b.hits_5, b.hits_6 });
            _ = fmtZ(&bench_l3_buf, "Melhor seed: {d} ({d} acertos) -> {s} | Checksum: {x:0>16}", .{ b.best_seed, b.best_hits, best_z, b.checksum });
        }
        DrawText(@ptrCast(&bench_l1_buf), 40, 514, 16, RAYWHITE);
        DrawText(@ptrCast(&bench_l2_buf), 40, 540, 16, RAYWHITE);
        DrawText(@ptrCast(&bench_l3_buf), 40, 566, 15, muted);

        EndDrawing();
    }
}
