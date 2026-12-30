"""Generate canonical golden oracle for SeedMoment v1."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

MASK64 = (1 << 64) - 1
MONTHS = (
    "Jan",
    "Fev",
    "Mar",
    "Abr",
    "Mai",
    "Jun",
    "Jul",
    "Ago",
    "Set",
    "Out",
    "Nov",
    "Dez",
)

# 43 timestamps adapted from D:\projetos\seedpython\seedpython.py (interpreted in UTC for portability)
SEEDPYTHON_DATETIMES = [
    (2026, 11, 18, 21, 29, 0),
    (2026, 11, 18, 13, 53, 0),
    (2026, 11, 17, 20, 47, 0),
    (2026, 11, 16, 12, 46, 0),
    (2026, 11, 11, 12, 23, 0),
    (2026, 11, 17, 10, 14, 0),
    (2026, 11, 16, 15, 9, 0),
    (2026, 11, 16, 15, 40, 0),
    (2026, 11, 18, 14, 40, 46),
    (2026, 11, 18, 12, 20, 39),
    (2026, 11, 18, 12, 20, 33),
    (2026, 11, 11, 10, 24, 27),
    (2026, 11, 17, 21, 44, 0),
    (2026, 11, 10, 14, 30, 32),
    (2026, 11, 15, 19, 34, 0),
    (2026, 11, 20, 13, 14, 53),
    (2026, 11, 16, 12, 46, 55),
    (2026, 11, 9, 12, 32, 55),
    (2026, 11, 7, 18, 42, 8),
    (2026, 11, 13, 12, 2, 11),
    (2026, 11, 19, 20, 32, 45),
    (2026, 11, 17, 13, 3, 39),
    (2026, 11, 11, 20, 0, 47),
    (2026, 11, 11, 20, 0, 48),
    (2026, 11, 13, 15, 28, 3),
    (2026, 11, 11, 20, 2, 15),
    (2026, 11, 11, 20, 2, 16),
    (2026, 11, 19, 10, 56, 0),
    (2026, 11, 19, 10, 57, 0),
    (2026, 11, 18, 9, 7, 14),
    (2026, 11, 19, 8, 49, 0),
    (2026, 11, 19, 8, 52, 0),
    (2026, 11, 19, 13, 49, 16),
    (2026, 11, 29, 0, 33, 28),
    (2026, 12, 2, 19, 48, 30),
    (2026, 12, 2, 15, 30, 29),
    (2026, 11, 16, 18, 0, 0),
    (2026, 12, 2, 20, 2, 41),
    (2026, 12, 2, 20, 2, 42),
    (2026, 11, 19, 19, 23, 31),
    (2026, 12, 1, 19, 53, 37),
    (2026, 12, 1, 19, 53, 0),
    (2026, 11, 29, 16, 15, 0),
]


class SplitMix64:
    __slots__ = ("state",)

    def __init__(self, seed: int) -> None:
        self.state = seed & MASK64

    def next_u64(self) -> int:
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK64
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
        return (z ^ (z >> 31)) & MASK64

    def next_bound(self, bound: int) -> int:
        threshold = ((1 << 64) - bound) % bound
        while True:
            r = self.next_u64()
            if r >= threshold:
                return r % bound


def draw_unique(rng: SplitMix64, count: int, min_val: int, max_val: int) -> list[int]:
    span = max_val - min_val + 1
    used = 0
    chosen: list[int] = []
    while len(chosen) < count:
        v = min_val + rng.next_bound(span)
        bit = 1 << v
        if not (used & bit):
            used |= bit
            chosen.append(v)
    chosen.sort()
    return chosen


def draw_all(seed: int) -> dict:
    rng = SplitMix64(seed)
    mega_sena = draw_unique(rng, 6, 1, 60)
    dupla_sena = draw_unique(rng, 6, 1, 50)
    lucky_month = MONTHS[rng.next_bound(12)]
    dia_de_sorte = draw_unique(rng, 7, 1, 30)
    loto_facil = draw_unique(rng, 15, 1, 25)
    return {
        "seed": seed & MASK64,
        "mega_sena": mega_sena,
        "dupla_sena": dupla_sena,
        "dia_de_sorte": dia_de_sorte,
        "lucky_month": lucky_month,
        "loto_facil": loto_facil,
    }


def run_bench_reference(start_seed: int, count: int, target: list[int]) -> dict:
    target_mask = 0
    for n in target:
        target_mask |= 1 << n

    checksum = 0xCBF29CE484222325
    hits_4 = 0
    hits_5 = 0
    hits_6 = 0
    best_hits = 0
    best_seed = start_seed & MASK64
    best_draw: list[int] = [0, 0, 0, 0, 0, 0]

    for i in range(count):
        s = (start_seed + i) & MASK64
        rng = SplitMix64(s)
        used = 0
        draw: list[int] = []
        while len(draw) < 6:
            v = 1 + rng.next_bound(60)
            bit = 1 << v
            if not (used & bit):
                used |= bit
                draw.append(v)
        draw.sort()

        m = (used & target_mask).bit_count()
        if m >= 4:
            hits_4 += 1
        if m >= 5:
            hits_5 += 1
        if m == 6:
            hits_6 += 1
        if i == 0 or m > best_hits:
            best_hits = m
            best_seed = s
            best_draw = draw

        for n in draw:
            checksum = ((checksum ^ n) * 0x100000001B3) & MASK64

    return {
        "start_seed": start_seed & MASK64,
        "count": count,
        "target": target,
        "hits_4": hits_4,
        "hits_5": hits_5,
        "hits_6": hits_6,
        "best_hits": best_hits,
        "best_seed": best_seed,
        "best_draw": best_draw,
        "checksum": f"{checksum:016x}",
    }


def main() -> None:
    edge_seeds = [0, 1, MASK64]
    ts_seeds = [
        int(datetime(*parts, tzinfo=timezone.utc).timestamp())
        for parts in SEEDPYTHON_DATETIMES
    ]
    all_seeds = edge_seeds + ts_seeds

    golden = {
        "spec_version": "seedmoment-v1",
        "draws": [draw_all(s) for s in all_seeds],
        "bench_cases": [
            run_bench_reference(1763500000, 10000, [7, 14, 23, 31, 42, 58]),
            run_bench_reference(0, 1000, [1, 2, 3, 4, 5, 6]),
        ],
    }

    out_path = Path(__file__).parent / "golden.json"
    out_path.write_text(json.dumps(golden, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path} ({len(golden['draws'])} draw cases, {len(golden['bench_cases'])} bench cases)")


if __name__ == "__main__":
    main()
