"""Golden oracle parity tests for Python SeedMoment implementation."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

GOLDEN_PATH = Path(__file__).resolve().parents[3] / "spec" / "golden.json"
GOLDEN = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))


def test_draw_all_matches_golden_oracle() -> None:
    from seedmoment.core import draw_all

    for expected in GOLDEN["draws"]:
        actual = draw_all(expected["seed"])
        assert actual == expected


def test_bench_matches_golden_oracle() -> None:
    from seedmoment.core import run_bench

    for case in GOLDEN["bench_cases"]:
        actual = run_bench(case["start_seed"], case["count"], case["target"])
        for key in (
            "start_seed",
            "count",
            "target",
            "hits_4",
            "hits_5",
            "hits_6",
            "best_hits",
            "best_seed",
            "best_draw",
            "checksum",
        ):
            assert actual[key] == case[key], f"Mismatch on {key}: {actual[key]} != {case[key]}"
        assert actual["elapsed_ms"] >= 0.0


def test_cli_draw_and_bench_contract() -> None:
    sample = GOLDEN["draws"][3]
    proc = subprocess.run(
        [sys.executable, "-m", "seedmoment", "draw", "--seed", str(sample["seed"])],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(proc.stdout.strip()) == sample

    proc_now = subprocess.run(
        [sys.executable, "-m", "seedmoment", "draw", "--now"],
        capture_output=True,
        text=True,
        check=True,
    )
    now_data = json.loads(proc_now.stdout.strip())
    assert isinstance(now_data["seed"], int) and now_data["seed"] > 1_700_000_000
    assert len(now_data["mega_sena"]) == 6
    assert len(now_data["loto_facil"]) == 15

    bench_case = GOLDEN["bench_cases"][1]
    target_csv = ",".join(str(x) for x in bench_case["target"])
    proc_bench = subprocess.run(
        [
            sys.executable,
            "-m",
            "seedmoment",
            "bench",
            "--start-seed",
            str(bench_case["start_seed"]),
            "--count",
            str(bench_case["count"]),
            "--target",
            target_csv,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    bench_out = json.loads(proc_bench.stdout.strip())
    assert bench_out["checksum"] == bench_case["checksum"]
    assert bench_out["best_seed"] == bench_case["best_seed"]
