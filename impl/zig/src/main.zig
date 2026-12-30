const std = @import("std");
const Io = std.Io;
const core = @import("core");
const ui = @import("ui.zig");

fn parseTarget(raw: []const u8) ![6]u8 {
    var out: [6]u8 = undefined;
    var mask: u64 = 0;
    var it = std.mem.splitScalar(u8, raw, ',');
    var idx: usize = 0;
    while (it.next()) |part| {
        const trimmed = std.mem.trim(u8, part, " \t\r\n");
        if (trimmed.len == 0) continue;
        if (idx >= 6) return error.InvalidTarget;
        const n = try std.fmt.parseInt(u8, trimmed, 10);
        if (n < 1 or n > 60) return error.InvalidTarget;
        const bit = @as(u64, 1) << @intCast(n);
        if ((mask & bit) != 0) return error.InvalidTarget;
        mask |= bit;
        out[idx] = n;
        idx += 1;
    }
    if (idx != 6) return error.InvalidTarget;
    return out;
}

fn nowUnixSecs(io: Io) u64 {
    const ns = Io.Clock.real.now(io).nanoseconds;
    return if (ns <= 0) 0 else @intCast(@divTrunc(ns, 1_000_000_000));
}

pub fn main(init: std.process.Init) !void {
    const arena = init.arena.allocator();
    const args = try init.minimal.args.toSlice(arena);
    const io = init.io;

    var stdout_buf: [2048]u8 = undefined;
    var stdout_fw: Io.File.Writer = .init(.stdout(), io, &stdout_buf);
    const stdout = &stdout_fw.interface;

    if (args.len < 2) {
        std.debug.print("Usage: seedmoment <draw|bench|ui> [options]\n", .{});
        std.process.exit(2);
    }

    const cmd = args[1];
    if (std.mem.eql(u8, cmd, "draw")) {
        var seed_opt: ?u64 = null;
        var use_now = false;
        var i: usize = 2;
        while (i < args.len) : (i += 1) {
            if (std.mem.eql(u8, args[i], "--seed") and i + 1 < args.len) {
                i += 1;
                seed_opt = try std.fmt.parseInt(u64, args[i], 10);
            } else if (std.mem.eql(u8, args[i], "--now")) {
                use_now = true;
            } else {
                std.debug.print("Unknown flag: {s}\n", .{args[i]});
                std.process.exit(2);
            }
        }
        const s: u64 = if (use_now)
            nowUnixSecs(io)
        else if (seed_opt) |v|
            v
        else {
            std.debug.print("Expected --seed <u64> or --now\n", .{});
            std.process.exit(2);
        };
        try core.writeDrawJson(stdout, core.drawAll(s));
        try stdout.flush();
        return;
    }

    if (std.mem.eql(u8, cmd, "bench")) {
        var start_opt: ?u64 = null;
        var count_opt: ?u64 = null;
        var target = [6]u8{ 7, 14, 23, 31, 42, 58 };
        var i: usize = 2;
        while (i < args.len) : (i += 1) {
            if (std.mem.eql(u8, args[i], "--start-seed") and i + 1 < args.len) {
                i += 1;
                start_opt = try std.fmt.parseInt(u64, args[i], 10);
            } else if (std.mem.eql(u8, args[i], "--count") and i + 1 < args.len) {
                i += 1;
                count_opt = try std.fmt.parseInt(u64, args[i], 10);
            } else if (std.mem.eql(u8, args[i], "--target") and i + 1 < args.len) {
                i += 1;
                target = try parseTarget(args[i]);
            } else {
                std.debug.print("Unknown flag: {s}\n", .{args[i]});
                std.process.exit(2);
            }
        }
        const ss = start_opt orelse {
            std.debug.print("Expected --start-seed and --count\n", .{});
            std.process.exit(2);
        };
        const cnt = count_opt orelse {
            std.debug.print("Expected --start-seed and --count\n", .{});
            std.process.exit(2);
        };
        const t0 = Io.Clock.awake.now(io);
        var res = core.runBenchCore(ss, cnt, target);
        const dt_ns = t0.durationTo(Io.Clock.awake.now(io)).nanoseconds;
        res.elapsed_ms = @as(f64, @floatFromInt(dt_ns)) / 1_000_000.0;
        res.seeds_per_sec = if (res.elapsed_ms > 0.0) @as(f64, @floatFromInt(res.count)) / (res.elapsed_ms / 1000.0) else 0.0;
        try core.writeBenchJson(stdout, res);
        try stdout.flush();
        return;
    }

    if (std.mem.eql(u8, cmd, "ui")) {
        ui.launchUi(io);
        return;
    }

    std.debug.print("Unknown subcommand: {s}\n", .{cmd});
    std.process.exit(2);
}
