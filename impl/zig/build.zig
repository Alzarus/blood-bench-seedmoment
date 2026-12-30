const std = @import("std");

pub fn build(b: *std.Build) void {
    const target = b.standardTargetOptions(.{});
    const optimize = b.standardOptimizeOption(.{});

    const core_mod = b.createModule(.{
        .root_source_file = b.path("src/core.zig"),
        .target = target,
        .optimize = optimize,
    });

    const exe_mod = b.createModule(.{
        .root_source_file = b.path("src/main.zig"),
        .target = target,
        .optimize = optimize,
        .imports = &.{
            .{ .name = "core", .module = core_mod },
        },
    });
    exe_mod.link_libc = true;
    exe_mod.addIncludePath(b.path("../c/vendor/raylib/include"));
    exe_mod.addObjectFile(b.path("../c/vendor/raylib/lib/libraylib.a"));
    exe_mod.linkSystemLibrary("opengl32", .{});
    exe_mod.linkSystemLibrary("gdi32", .{});
    exe_mod.linkSystemLibrary("winmm", .{});

    const exe = b.addExecutable(.{
        .name = "seedmoment",
        .root_module = exe_mod,
    });
    b.installArtifact(exe);

    const check_step = b.step("check", "Typecheck without emitting binary");
    check_step.dependOn(&exe.step);

    const core_tests = b.addTest(.{
        .root_module = core_mod,
    });
    const run_core_tests = b.addRunArtifact(core_tests);
    const test_step = b.step("test", "Run golden unit tests");
    test_step.dependOn(&run_core_tests.step);
}
