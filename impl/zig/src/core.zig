const std = @import("std");

pub const MONTHS = [12][]const u8{
    "Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
    "Jul", "Ago", "Set", "Out", "Nov", "Dez",
};

pub const SplitMix64 = struct {
    state: u64,

    pub inline fn init(seed: u64) SplitMix64 {
        return .{ .state = seed };
    }

    pub inline fn nextU64(self: *SplitMix64) u64 {
        self.state +%= 0x9E3779B97F4A7C15;
        var z = self.state;
        z = (z ^ (z >> 30)) *% 0xBF58476D1CE4E5B9;
        z = (z ^ (z >> 27)) *% 0x94D049BB133111EB;
        return z ^ (z >> 31);
    }

    pub inline fn nextBound(self: *SplitMix64, bound: u64) u64 {
        const threshold = (@as(u64, 0) -% bound) % bound;
        while (true) {
            const r = self.nextU64();
            if (r >= threshold) return r % bound;
        }
    }
};

inline fn sortU8(arr: []u8) void {
    var i: usize = 1;
    while (i < arr.len) : (i += 1) {
        const key = arr[i];
        var j = i;
        while (j > 0 and arr[j - 1] > key) {
            arr[j] = arr[j - 1];
            j -= 1;
        }
        arr[j] = key;
    }
}

fn drawUnique(comptime N: usize, rng: *SplitMix64, min_val: u64, max_val: u64) [N]u8 {
    const span = max_val - min_val + 1;
    var used: u64 = 0;
    var out: [N]u8 = undefined;
    var count: usize = 0;
    while (count < N) {
        const v = min_val + rng.nextBound(span);
        const bit = @as(u64, 1) << @intCast(v);
        if ((used & bit) == 0) {
            used |= bit;
            out[count] = @intCast(v);
            count += 1;
        }
    }
    sortU8(&out);
    return out;
}

pub const DrawResult = struct {
    seed: u64,
    mega_sena: [6]u8,
    dupla_sena: [6]u8,
    dia_de_sorte: [7]u8,
    lucky_month: []const u8,
    loto_facil: [15]u8,
};

pub const BenchResult = struct {
    start_seed: u64,
    count: u64,
    target: [6]u8,
    hits_4: u64,
    hits_5: u64,
    hits_6: u64,
    best_hits: u8,
    best_seed: u64,
    best_draw: [6]u8,
    checksum: u64,
    elapsed_ms: f64,
    seeds_per_sec: f64,
};

pub fn drawAll(seed: u64) DrawResult {
    var rng = SplitMix64.init(seed);
    const mega_sena = drawUnique(6, &rng, 1, 60);
    const dupla_sena = drawUnique(6, &rng, 1, 50);
    const lucky_month = MONTHS[@intCast(rng.nextBound(12))];
    const dia_de_sorte = drawUnique(7, &rng, 1, 30);
    const loto_facil = drawUnique(15, &rng, 1, 25);
    return .{
        .seed = seed,
        .mega_sena = mega_sena,
        .dupla_sena = dupla_sena,
        .dia_de_sorte = dia_de_sorte,
        .lucky_month = lucky_month,
        .loto_facil = loto_facil,
    };
}

pub fn runBenchCore(start_seed: u64, count: u64, target: [6]u8) BenchResult {
    var target_mask: u64 = 0;
    for (target) |n| {
        target_mask |= @as(u64, 1) << @intCast(n);
    }

    var checksum: u64 = 0xCBF29CE484222325;
    var hits_4: u64 = 0;
    var hits_5: u64 = 0;
    var hits_6: u64 = 0;
    var best_hits: u8 = 0;
    var best_seed: u64 = start_seed;
    var best_draw: [6]u8 = .{ 0, 0, 0, 0, 0, 0 };
    const threshold60: u64 = (@as(u64, 0) -% 60) % 60;

    var i: u64 = 0;
    while (i < count) : (i += 1) {
        const s = start_seed +% i;
        var rng = SplitMix64.init(s);
        var used: u64 = 0;
        var draw: [6]u8 = undefined;
        var idx: usize = 0;
        while (idx < 6) {
            const v: u64 = while (true) {
                const r = rng.nextU64();
                if (r >= threshold60) break 1 + (r % 60);
            };
            const bit = @as(u64, 1) << @intCast(v);
            if ((used & bit) == 0) {
                used |= bit;
                draw[idx] = @intCast(v);
                idx += 1;
            }
        }
        sortU8(&draw);

        const m: u8 = @intCast(@popCount(used & target_mask));
        if (m >= 4) {
            hits_4 += 1;
            if (m >= 5) {
                hits_5 += 1;
                if (m == 6) {
                    hits_6 += 1;
                }
            }
        }
        if (i == 0 or m > best_hits) {
            best_hits = m;
            best_seed = s;
            best_draw = draw;
        }
        for (draw) |n| {
            checksum = (checksum ^ @as(u64, n)) *% 0x100000001B3;
        }
    }

    return .{
        .start_seed = start_seed,
        .count = count,
        .target = target,
        .hits_4 = hits_4,
        .hits_5 = hits_5,
        .hits_6 = hits_6,
        .best_hits = best_hits,
        .best_seed = best_seed,
        .best_draw = best_draw,
        .checksum = checksum,
        .elapsed_ms = 0.0,
        .seeds_per_sec = 0.0,
    };
}

pub fn writeSliceJson(writer: anytype, slice: []const u8) !void {
    try writer.writeByte('[');
    for (slice, 0..) |v, idx| {
        if (idx > 0) try writer.writeByte(',');
        try writer.print("{d}", .{v});
    }
    try writer.writeByte(']');
}

pub fn writeDrawJson(writer: anytype, d: DrawResult) !void {
    try writer.print("{{\"seed\":{d},\"mega_sena\":", .{d.seed});
    try writeSliceJson(writer, &d.mega_sena);
    try writer.writeAll(",\"dupla_sena\":");
    try writeSliceJson(writer, &d.dupla_sena);
    try writer.writeAll(",\"dia_de_sorte\":");
    try writeSliceJson(writer, &d.dia_de_sorte);
    try writer.print(",\"lucky_month\":\"{s}\",\"loto_facil\":", .{d.lucky_month});
    try writeSliceJson(writer, &d.loto_facil);
    try writer.writeAll("}\n");
}

pub fn writeBenchJson(writer: anytype, b: BenchResult) !void {
    try writer.print("{{\"start_seed\":{d},\"count\":{d},\"target\":", .{ b.start_seed, b.count });
    try writeSliceJson(writer, &b.target);
    try writer.print(
        ",\"hits_4\":{d},\"hits_5\":{d},\"hits_6\":{d},\"best_hits\":{d},\"best_seed\":{d},\"best_draw\":",
        .{ b.hits_4, b.hits_5, b.hits_6, b.best_hits, b.best_seed },
    );
    try writeSliceJson(writer, &b.best_draw);
    try writer.print(
        ",\"checksum\":\"{x:0>16}\",\"elapsed_ms\":{d:.3},\"seeds_per_sec\":{d:.1}}}\n",
        .{ b.checksum, b.elapsed_ms, b.seeds_per_sec },
    );
}

pub fn benchNonce() u64 {
    return 420001;
}

test "drawAll matches golden seed 0 and max u64" {
    const r = drawAll(0);
    try std.testing.expectEqualSlices(u8, &.{ 1, 5, 8, 20, 31, 56 }, &r.mega_sena);
    try std.testing.expectEqualStrings("Abr", r.lucky_month);
    const rmax = drawAll(std.math.maxInt(u64));
    try std.testing.expectEqual(std.math.maxInt(u64), rmax.seed);
}

test "runBenchCore matches golden checksum" {
    const res = runBenchCore(1763500000, 10000, .{ 7, 14, 23, 31, 42, 58 });
    try std.testing.expectEqual(@as(u64, 0xe51d10dc45359d7c), res.checksum);
    try std.testing.expectEqual(@as(u64, 1763500938), res.best_seed);
    try std.testing.expectEqual(@as(u64, 5), res.hits_4);
}
