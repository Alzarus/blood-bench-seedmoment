"""Automated multi-language benchmark runner for SeedMoment v1.

Collects parity verification, clean/incremental build & test timings,
CPU benchmark latency statistics (min/p50/p95/p99/mean/stddev), peak RSS,
binary sizes, cold start, SLOC, and dependency counts.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psutil

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = REPO_ROOT / "spec" / "golden.json"
RESULTS_ROOT = REPO_ROOT / "results"
ALL_LANGS = ("python", "blood", "rust", "zig", "c")


def get_augmented_env() -> dict[str, str]:
    env = os.environ.copy()
    local_app = Path(os.environ.get("LOCALAPPDATA", ""))
    extra_dirs = [
        str(Path.home() / ".blood" / "bin"),
        str(Path.home() / ".blood"),
        str(Path.home() / ".cargo" / "bin"),
    ]
    llvm_root = local_app / "llvm"
    if llvm_root.exists():
        for child in sorted(llvm_root.iterdir(), reverse=True):
            clang = child / "bin" / "clang.exe"
            if clang.exists():
                extra_dirs.append(str(clang.parent))
                env["BLOOD_CC"] = str(clang)
                break
    zig_root = local_app / "zig"
    if zig_root.exists():
        for child in sorted(zig_root.iterdir(), reverse=True):
            if child.is_dir() and (child / "zig.exe").exists():
                extra_dirs.append(str(child))
                break
    env["ZIG_GLOBAL_CACHE_DIR"] = str(local_app / "zig-cache")
    existing = env.get("PATH", "")
    env["PATH"] = os.pathsep.join(extra_dirs + [existing])
    return env


def run_cmd_with_peak_rss(
    cmd: list[str],
    cwd: Path,
    env: dict[str, str],
    timeout: int = 300,
) -> dict[str, Any]:
    """Run subprocess and measure wall time + peak RSS (KB) via psutil polling.

    Uses temporary files for stdout/stderr so verbose compilers (e.g. cargo)
    cannot deadlock on Windows pipe buffer limits.
    """
    resolved = shutil.which(cmd[0], path=env.get("PATH")) if cmd else None
    exec_cmd = [resolved] + cmd[1:] if resolved else cmd
    t0 = time.perf_counter()
    with tempfile.TemporaryFile(mode="w+b") as out_f, tempfile.TemporaryFile(mode="w+b") as err_f:
        proc = subprocess.Popen(
            exec_cmd,
            cwd=str(cwd),
            env=env,
            stdout=out_f,
            stderr=err_f,
        )
        peak_rss_bytes = 0
        try:
            ps_proc = psutil.Process(proc.pid)
        except psutil.NoSuchProcess:
            ps_proc = None

        while proc.poll() is None:
            if ps_proc is not None:
                try:
                    mi = ps_proc.memory_info()
                    rss = getattr(mi, "peak_wset", mi.rss)
                    if rss > peak_rss_bytes:
                        peak_rss_bytes = rss
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            if time.perf_counter() - t0 > timeout:
                proc.kill()
                proc.wait()
                raise TimeoutError(f"Command timed out after {timeout}s: {cmd}")
            time.sleep(0.005)

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if ps_proc is not None:
            try:
                mi = ps_proc.memory_info()
                rss = getattr(mi, "peak_wset", mi.rss)
                if rss > peak_rss_bytes:
                    peak_rss_bytes = rss
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        out_f.seek(0)
        err_f.seek(0)
        stdout = out_f.read().decode("utf-8", errors="replace")
        stderr = err_f.read().decode("utf-8", errors="replace")

    return {
        "returncode": proc.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "elapsed_ms": elapsed_ms,
        "peak_rss_kb": round(peak_rss_bytes / 1024.0, 1),
    }


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = (len(ordered) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(ordered) - 1)
    if f == c:
        return ordered[f]
    return ordered[f] + (ordered[c] - ordered[f]) * (k - f)


def summarize_samples(samples: list[float]) -> dict[str, float]:
    return {
        "runs": len(samples),
        "min_ms": round(min(samples), 3),
        "p50_ms": round(percentile(samples, 50), 3),
        "p95_ms": round(percentile(samples, 95), 3),
        "p99_ms": round(percentile(samples, 99), 3),
        "max_ms": round(max(samples), 3),
        "mean_ms": round(statistics.mean(samples), 3),
        "stddev_ms": round(statistics.stdev(samples), 3) if len(samples) > 1 else 0.0,
    }


def count_sloc(path: Path) -> int:
    if not path.exists():
        return 0
    total = 0
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith(("//", "#", "/*", "*", "*/", "--")):
            continue
        total += 1
    return total


@dataclass
class LangSpec:
    name: str
    workdir: Path
    version_cmd: list[str]
    clean_dirs: list[Path]
    build_release_cmd: list[str] | None
    build_debug_cmd: list[str] | None
    check_cmd: list[str]
    test_cmd: list[str]
    run_prefix: list[str]
    binary_path: Path | None
    mutate_file: Path
    mutate_marker: str
    core_files: list[Path]
    ui_files: list[Path]
    test_files: list[Path]
    direct_deps: int
    ui_toolkit: str


def build_lang_specs(env: dict[str, str]) -> dict[str, LangSpec]:
    py_venv = REPO_ROOT / "impl" / "python" / ".venv" / "Scripts" / "python.exe"
    py_exe = str(py_venv) if py_venv.exists() else sys.executable

    blood_bin = REPO_ROOT / "impl" / "blood" / "seedmoment.exe"

    return {
        "python": LangSpec(
            name="python",
            workdir=REPO_ROOT / "impl" / "python",
            version_cmd=[py_exe, "--version"],
            clean_dirs=[],
            build_release_cmd=None,
            build_debug_cmd=None,
            check_cmd=[py_exe, "-m", "py_compile", "src/seedmoment/core.py"],
            test_cmd=["uv", "run", "pytest", "-q"],
            run_prefix=[py_exe, "-m", "seedmoment"],
            binary_path=None,
            mutate_file=REPO_ROOT / "impl" / "python" / "src" / "seedmoment" / "core.py",
            mutate_marker="# BENCH_MUTATION_MARKER",
            core_files=[
                REPO_ROOT / "impl" / "python" / "src" / "seedmoment" / "core.py",
                REPO_ROOT / "impl" / "python" / "src" / "seedmoment" / "cli.py",
                REPO_ROOT / "impl" / "python" / "src" / "seedmoment" / "__init__.py",
                REPO_ROOT / "impl" / "python" / "src" / "seedmoment" / "__main__.py",
            ],
            ui_files=[REPO_ROOT / "impl" / "python" / "src" / "seedmoment" / "ui.py"],
            test_files=[REPO_ROOT / "impl" / "python" / "tests" / "test_golden.py"],
            direct_deps=0,
            ui_toolkit="tkinter (stdlib)",
        ),
        "blood": LangSpec(
            name="blood",
            workdir=REPO_ROOT / "impl" / "blood",
            version_cmd=["blood", "--version"],
            clean_dirs=[],
            build_release_cmd=["blood", "build", "--release", "-o", "seedmoment.exe"],
            build_debug_cmd=["blood", "build", "--dev", "-o", "seedmoment_dev.exe"],
            check_cmd=["blood", "check"],
            test_cmd=["blood", "test"],
            run_prefix=[str(blood_bin)],
            binary_path=blood_bin,
            mutate_file=REPO_ROOT / "impl" / "blood" / "core.blood",
            mutate_marker="// BENCH_MUTATION_MARKER",
            core_files=[
                REPO_ROOT / "impl" / "blood" / "core.blood",
                REPO_ROOT / "impl" / "blood" / "main.blood",
            ],
            ui_files=[REPO_ROOT / "impl" / "blood" / "ui.blood"],
            test_files=[REPO_ROOT / "impl" / "blood" / "golden_tests.blood"],
            direct_deps=2,
            ui_toolkit="pkg/ui + ui.app (GPU nativo built-in)",
        ),
        "rust": LangSpec(
            name="rust",
            workdir=REPO_ROOT / "impl" / "rust",
            version_cmd=["rustc", "--version"],
            clean_dirs=[REPO_ROOT / "impl" / "rust" / "target"],
            build_release_cmd=["cargo", "build", "--release"],
            build_debug_cmd=["cargo", "build"],
            check_cmd=["cargo", "check"],
            test_cmd=["cargo", "test", "--quiet"],
            run_prefix=[str(REPO_ROOT / "impl" / "rust" / "target" / "release" / "seedmoment.exe")],
            binary_path=REPO_ROOT / "impl" / "rust" / "target" / "release" / "seedmoment.exe",
            mutate_file=REPO_ROOT / "impl" / "rust" / "src" / "core.rs",
            mutate_marker="// BENCH_MUTATION_MARKER",
            core_files=[
                REPO_ROOT / "impl" / "rust" / "src" / "lib.rs",
                REPO_ROOT / "impl" / "rust" / "src" / "core.rs",
                REPO_ROOT / "impl" / "rust" / "src" / "main.rs",
            ],
            ui_files=[REPO_ROOT / "impl" / "rust" / "src" / "ui.rs"],
            test_files=[REPO_ROOT / "impl" / "rust" / "tests" / "golden_test.rs"],
            direct_deps=1,
            ui_toolkit="iced 0.14 (wgpu)",
        ),
        "zig": LangSpec(
            name="zig",
            workdir=REPO_ROOT / "impl" / "zig",
            version_cmd=["zig", "version"],
            clean_dirs=[REPO_ROOT / "impl" / "zig" / "zig-out", REPO_ROOT / "impl" / "zig" / ".zig-cache"],
            build_release_cmd=["zig", "build", "-Doptimize=ReleaseFast"],
            build_debug_cmd=["zig", "build"],
            check_cmd=["zig", "build", "check"],
            test_cmd=["zig", "build", "test"],
            run_prefix=[str(REPO_ROOT / "impl" / "zig" / "zig-out" / "bin" / "seedmoment.exe")],
            binary_path=REPO_ROOT / "impl" / "zig" / "zig-out" / "bin" / "seedmoment.exe",
            mutate_file=REPO_ROOT / "impl" / "zig" / "src" / "core.zig",
            mutate_marker="// BENCH_MUTATION_MARKER",
            core_files=[
                REPO_ROOT / "impl" / "zig" / "src" / "core.zig",
                REPO_ROOT / "impl" / "zig" / "src" / "main.zig",
            ],
            ui_files=[REPO_ROOT / "impl" / "zig" / "src" / "ui.zig"],
            test_files=[REPO_ROOT / "impl" / "zig" / "src" / "core.zig"],
            direct_deps=1,
            ui_toolkit="raylib 6.2 (OpenGL GPU)",
        ),
        "c": LangSpec(
            name="c",
            workdir=REPO_ROOT / "impl" / "c",
            version_cmd=["zig", "cc", "--version"],
            clean_dirs=[REPO_ROOT / "impl" / "c" / "bin"],
            build_release_cmd=["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "build.ps1", "-Mode", "release"],
            build_debug_cmd=["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "build.ps1", "-Mode", "debug"],
            check_cmd=["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "build.ps1", "-Mode", "check"],
            test_cmd=["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "build.ps1", "-Mode", "test"],
            run_prefix=[str(REPO_ROOT / "impl" / "c" / "bin" / "seedmoment.exe")],
            binary_path=REPO_ROOT / "impl" / "c" / "bin" / "seedmoment.exe",
            mutate_file=REPO_ROOT / "impl" / "c" / "src" / "core.c",
            mutate_marker="// BENCH_MUTATION_MARKER",
            core_files=[
                REPO_ROOT / "impl" / "c" / "src" / "core.h",
                REPO_ROOT / "impl" / "c" / "src" / "core.c",
                REPO_ROOT / "impl" / "c" / "src" / "main.c",
            ],
            ui_files=[REPO_ROOT / "impl" / "c" / "src" / "ui.c"],
            test_files=[REPO_ROOT / "impl" / "c" / "tests" / "test_golden.c"],
            direct_deps=1,
            ui_toolkit="raylib 6.2 (OpenGL GPU)",
        ),
    }


def detect_transitive_deps(spec: LangSpec) -> int:
    if spec.name == "rust":
        lock = spec.workdir / "Cargo.lock"
        if lock.exists():
            return lock.read_text(encoding="utf-8", errors="ignore").count("\n[[package]]")
    if spec.name == "blood":
        lock = spec.workdir / "package.lock"
        if lock.exists():
            return lock.read_text(encoding="utf-8", errors="ignore").count("LockedDep {")
    return spec.direct_deps


def verify_parity(spec: LangSpec, golden: dict[str, Any], env: dict[str, str]) -> dict[str, Any]:
    """Verify golden draw cases, --now, and golden bench cases."""
    checked_draws = 0
    sample_indices = [0, 1, 2, 3, 10, 25, len(golden["draws"]) - 1]
    for idx in sample_indices:
        expected = golden["draws"][idx]
        res = run_cmd_with_peak_rss(
            spec.run_prefix + ["draw", "--seed", str(expected["seed"])],
            spec.workdir,
            env,
        )
        if res["returncode"] != 0:
            return {"ok": False, "error": f"draw --seed failed: {res['stderr']}"}
        actual = json.loads(res["stdout"].strip())
        if actual != expected:
            return {
                "ok": False,
                "error": f"draw mismatch at seed={expected['seed']}: {actual} != {expected}",
            }
        checked_draws += 1

    now_res = run_cmd_with_peak_rss(spec.run_prefix + ["draw", "--now"], spec.workdir, env)
    if now_res["returncode"] != 0:
        return {"ok": False, "error": f"draw --now failed: {now_res['stderr']}"}
    now_json = json.loads(now_res["stdout"].strip())
    if not isinstance(now_json.get("seed"), int) or now_json["seed"] < 1_700_000_000:
        return {"ok": False, "error": f"invalid --now seed: {now_json}"}

    checked_benches = 0
    for case in golden["bench_cases"]:
        target_csv = ",".join(str(x) for x in case["target"])
        res = run_cmd_with_peak_rss(
            spec.run_prefix
            + [
                "bench",
                "--start-seed",
                str(case["start_seed"]),
                "--count",
                str(case["count"]),
                "--target",
                target_csv,
            ],
            spec.workdir,
            env,
        )
        if res["returncode"] != 0:
            return {"ok": False, "error": f"bench failed: {res['stderr']}"}
        actual = json.loads(res["stdout"].strip())
        for key in ("hits_4", "hits_5", "hits_6", "best_hits", "best_seed", "best_draw", "checksum"):
            if actual.get(key) != case[key]:
                return {
                    "ok": False,
                    "error": f"bench mismatch on {key}: {actual.get(key)} != {case[key]}",
                }
        checked_benches += 1

    return {"ok": True, "checked_draws": checked_draws, "checked_benches": checked_benches}


def measure_incremental(spec: LangSpec, env: dict[str, str]) -> dict[str, float | None]:
    """Mutate 1 real semantic line (bench_nonce constant) in mutate_file, time check & test, and revert safely."""
    if not spec.mutate_file.exists():
        return {"incremental_check_ms": None, "incremental_test_ms": None}
    original = spec.mutate_file.read_text(encoding="utf-8")
    # Warm cache before incremental measurement
    run_cmd_with_peak_rss(spec.check_cmd, spec.workdir, env)
    run_cmd_with_peak_rss(spec.test_cmd, spec.workdir, env)

    nonce_val = str(420002 + (int(time.time()) % 10000))
    if "420001" in original:
        mutated = original.replace("420001", nonce_val, 1)
    else:
        mutated = original + f"\n{spec.mutate_marker} {nonce_val}\n"
    try:
        spec.mutate_file.write_text(mutated, encoding="utf-8")
        check_res = run_cmd_with_peak_rss(spec.check_cmd, spec.workdir, env)
        test_res = run_cmd_with_peak_rss(spec.test_cmd, spec.workdir, env)
        return {
            "incremental_check_ms": round(check_res["elapsed_ms"], 3) if check_res["returncode"] == 0 else None,
            "incremental_test_ms": round(test_res["elapsed_ms"], 3) if test_res["returncode"] == 0 else None,
        }
    finally:
        spec.mutate_file.write_text(original, encoding="utf-8")


def measure_ui_smoke(spec: LangSpec, env: dict[str, str]) -> dict[str, Any]:
    """Launch `ui` briefly on Windows, verify it stays alive without crashing, measure idle RSS, and close."""
    ui_cmd = spec.run_prefix + ["ui"]
    resolved = shutil.which(ui_cmd[0], path=env.get("PATH")) if ui_cmd else None
    if resolved:
        ui_cmd = [resolved] + ui_cmd[1:]
    proc = subprocess.Popen(
        ui_cmd,
        cwd=str(spec.workdir),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    time.sleep(2.0)
    rc = proc.poll()
    if rc is not None:
        out, err = proc.communicate(timeout=5)
        return {
            "launched_ok": False,
            "exit_code": rc,
            "idle_rss_mb": None,
            "stderr": (err or out).strip()[-500:],
        }
    rss_mb = None
    try:
        ps_proc = psutil.Process(proc.pid)
        rss_mb = round(ps_proc.memory_info().rss / (1024 * 1024), 2)
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass
    proc.terminate()
    try:
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=3)
    return {
        "launched_ok": True,
        "exit_code": None,
        "idle_rss_mb": rss_mb,
        "stderr": "",
    }


def measure_language(
    spec: LangSpec,
    golden: dict[str, Any],
    env: dict[str, str],
    count: int,
    python_count: int,
    runs: int,
    warmups: int,
    verify_only: bool,
    skip_clean_build: bool,
) -> dict[str, Any]:
    print(f"\n=== [{spec.name}] ===")
    if not spec.workdir.exists():
        return {"status": "missing", "error": f"{spec.workdir} not found"}

    ver_res = run_cmd_with_peak_rss(spec.version_cmd, spec.workdir, env)
    version_str = (ver_res["stdout"].strip() or ver_res["stderr"].strip()).splitlines()[0] if ver_res["returncode"] == 0 else "unavailable"

    entry: dict[str, Any] = {
        "language": spec.name,
        "compiler_version": version_str,
        "ui_toolkit": spec.ui_toolkit,
        "status": "ok",
    }

    # Build release if compiled
    clean_release_ms: float | None = None
    if spec.build_release_cmd:
        if not verify_only and not skip_clean_build:
            for d in spec.clean_dirs:
                if d.exists():
                    shutil.rmtree(d, ignore_errors=True)
            b_res = run_cmd_with_peak_rss(spec.build_release_cmd, spec.workdir, env, timeout=600)
            if b_res["returncode"] != 0:
                return {**entry, "status": "build_failed", "error": b_res["stderr"][-1500:]}
            clean_release_ms = round(b_res["elapsed_ms"], 3)
        elif spec.binary_path and not spec.binary_path.exists():
            b_res = run_cmd_with_peak_rss(spec.build_release_cmd, spec.workdir, env, timeout=600)
            if b_res["returncode"] != 0:
                return {**entry, "status": "build_failed", "error": b_res["stderr"][-1500:]}

    # Resolve Blood binary dynamically if build output path differs
    if spec.name == "blood" and (spec.binary_path is None or not spec.binary_path.exists()):
        for candidate in (
            spec.workdir / "build" / "seedmoment.exe",
            spec.workdir / "target" / "release" / "seedmoment.exe",
            spec.workdir / "seedmoment.exe",
        ):
            if candidate.exists():
                spec.binary_path = candidate
                spec.run_prefix = [str(candidate)]
                break

    # Parity verification
    parity = verify_parity(spec, golden, env)
    entry["parity"] = parity
    if not parity["ok"]:
        entry["status"] = "parity_failed"
        print(f"  PARITY FAILED: {parity['error']}")
        return entry
    print(f"  Parity OK ({parity['checked_draws']} draws, {parity['checked_benches']} benches)")

    if verify_only:
        return entry

    # Cold start measurement (5 runs of draw --seed)
    cold_samples = []
    for _ in range(5):
        r = run_cmd_with_peak_rss(spec.run_prefix + ["draw", "--seed", "1763500000"], spec.workdir, env)
        if r["returncode"] == 0:
            cold_samples.append(r["elapsed_ms"])

    # CPU benchmark runs
    eff_count = python_count if spec.name == "python" else count
    bench_cmd = spec.run_prefix + [
        "bench",
        "--start-seed",
        "1763500000",
        "--count",
        str(eff_count),
        "--target",
        "7,14,23,31,42,58",
    ]
    for _ in range(warmups):
        run_cmd_with_peak_rss(bench_cmd, spec.workdir, env)

    wall_samples: list[float] = []
    internal_samples: list[float] = []
    rss_samples: list[float] = []
    last_checksum = ""
    for _ in range(runs):
        r = run_cmd_with_peak_rss(bench_cmd, spec.workdir, env)
        if r["returncode"] != 0:
            return {**entry, "status": "bench_failed", "error": r["stderr"][-1000:]}
        payload = json.loads(r["stdout"].strip())
        wall_samples.append(r["elapsed_ms"])
        internal_samples.append(float(payload["elapsed_ms"]))
        rss_samples.append(r["peak_rss_kb"])
        last_checksum = payload["checksum"]

    wall_stats = summarize_samples(wall_samples)
    int_stats = summarize_samples(internal_samples)
    p50_sec = int_stats["p50_ms"] / 1000.0 if int_stats["p50_ms"] > 0 else 1e-9
    seeds_per_sec_p50 = round(eff_count / p50_sec, 1)

    # Incremental check/test timing
    inc = measure_incremental(spec, env)

    # UI smoke test (2s window launch + idle RSS on Windows)
    ui_smoke = measure_ui_smoke(spec, env)

    # Static metrics
    sloc_core = sum(count_sloc(p) for p in spec.core_files)
    sloc_ui = sum(count_sloc(p) for p in spec.ui_files)
    sloc_tests = sum(count_sloc(p) for p in spec.test_files)
    bin_size = spec.binary_path.stat().st_size if spec.binary_path and spec.binary_path.exists() else None

    entry["build"] = {
        "clean_build_release_ms": clean_release_ms,
        "incremental_check_ms": inc["incremental_check_ms"],
        "incremental_test_ms": inc["incremental_test_ms"],
    }
    entry["runtime"] = {
        "bench_count": eff_count,
        "checksum": last_checksum,
        "wall_ms": wall_stats,
        "internal_ms": int_stats,
        "seeds_per_sec_p50": seeds_per_sec_p50,
        "cold_start_ms": summarize_samples(cold_samples),
        "peak_rss_kb_median": round(statistics.median(rss_samples), 1) if rss_samples else 0.0,
        "binary_size_bytes": bin_size,
    }
    entry["ui"] = ui_smoke
    entry["code"] = {
        "sloc_core": sloc_core,
        "sloc_ui": sloc_ui,
        "sloc_tests": sloc_tests,
        "sloc_total": sloc_core + sloc_ui,
        "direct_deps": spec.direct_deps,
        "transitive_deps": detect_transitive_deps(spec),
    }

    print(
        f"  Bench ({eff_count:,} seeds): internal p50={int_stats['p50_ms']}ms "
        f"({seeds_per_sec_p50:,.0f} seeds/s) | inc_check={inc['incremental_check_ms']}ms | "
        f"ui_ok={ui_smoke['launched_ok']} ({ui_smoke['idle_rss_mb']}MB) | bin={bin_size or 'N/A'}B"
    )
    return entry


def collect_machine_info() -> dict[str, Any]:
    return {
        "os": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count_logical": os.cpu_count(),
        "ram_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="SeedMoment multi-language benchmark runner")
    parser.add_argument("--langs", default="all", help="Comma-separated languages or 'all'")
    parser.add_argument("--count", type=int, default=5_000_000, help="Seeds per bench run (native languages)")
    parser.add_argument("--python-count", type=int, default=100_000, help="Seeds per bench run for Python")
    parser.add_argument("--runs", type=int, default=10, help="Measured runs per language")
    parser.add_argument("--warmups", type=int, default=3, help="Warmup runs per language")
    parser.add_argument("--verify-only", action="store_true", help="Only verify golden parity")
    parser.add_argument("--skip-clean-build", action="store_true", help="Reuse existing release binaries")
    parser.add_argument("--run-id", default="", help="Optional run folder name")
    args = parser.parse_args()

    env = get_augmented_env()
    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    specs = build_lang_specs(env)
    selected = list(ALL_LANGS) if args.langs == "all" else [x.strip() for x in args.langs.split(",") if x.strip()]

    results: dict[str, Any] = {
        "spec_version": golden["spec_version"],
        "environment": collect_machine_info(),
        "config": {
            "native_count": args.count,
            "python_count": args.python_count,
            "runs": args.runs,
            "warmups": args.warmups,
        },
        "languages": {},
    }

    all_ok = True
    for lang in selected:
        if lang not in specs:
            print(f"Unknown language: {lang}", file=sys.stderr)
            return 2
        res = measure_language(
            specs[lang],
            golden,
            env,
            count=args.count,
            python_count=args.python_count,
            runs=args.runs,
            warmups=args.warmups,
            verify_only=args.verify_only,
            skip_clean_build=args.skip_clean_build,
        )
        results["languages"][lang] = res
        if res["status"] != "ok":
            all_ok = False

    if not args.verify_only:
        run_id = args.run_id or datetime.now().strftime("%Y%m%d-%H%M%S")
        out_dir = RESULTS_ROOT / run_id
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "metrics.json"
        out_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        print(f"\nSaved metrics to {out_path}")

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
