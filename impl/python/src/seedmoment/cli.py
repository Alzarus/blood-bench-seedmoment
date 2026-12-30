"""CLI interface for SeedMoment Python implementation."""

from __future__ import annotations

import argparse
import json
import sys
import time

from seedmoment.core import draw_all, run_bench


def parse_target(raw: str) -> list[int]:
    nums = [int(part.strip()) for part in raw.split(",") if part.strip()]
    if len(nums) != 6 or len(set(nums)) != 6 or any(n < 1 or n > 60 for n in nums):
        raise argparse.ArgumentTypeError("target must have 6 unique integers in 1..60")
    return nums


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="seedmoment")
    sub = parser.add_subparsers(dest="command", required=True)

    p_draw = sub.add_parser("draw")
    group = p_draw.add_mutually_exclusive_group(required=True)
    group.add_argument("--seed", type=int)
    group.add_argument("--now", action="store_true")

    p_bench = sub.add_parser("bench")
    p_bench.add_argument("--start-seed", type=int, required=True)
    p_bench.add_argument("--count", type=int, required=True)
    p_bench.add_argument("--target", type=parse_target, default=[7, 14, 23, 31, 42, 58])

    sub.add_parser("ui")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "draw":
        seed_val = int(time.time()) if args.now else args.seed
        print(json.dumps(draw_all(seed_val), separators=(",", ":")))
        return 0
    if args.command == "bench":
        result = run_bench(args.start_seed, args.count, args.target)
        print(json.dumps(result, separators=(",", ":")))
        return 0
    if args.command == "ui":
        from seedmoment.ui import launch_ui

        launch_ui()
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
