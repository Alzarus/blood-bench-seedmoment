"""Canonical SeedMoment v1 core (SplitMix64, draws, and reverse search)."""

from __future__ import annotations

import time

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


def run_bench(start_seed: int, count: int, target: list[int]) -> dict:
    t0 = time.perf_counter()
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

    threshold60 = ((1 << 64) - 60) % 60
    mask64 = MASK64

    for i in range(count):
        s = (start_seed + i) & mask64
        state = s
        used = 0
        draw: list[int] = []
        while len(draw) < 6:
            while True:
                state = (state + 0x9E3779B97F4A7C15) & mask64
                z = state
                z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & mask64
                z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & mask64
                r = (z ^ (z >> 31)) & mask64
                if r >= threshold60:
                    v = 1 + (r % 60)
                    break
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
            checksum = ((checksum ^ n) * 0x100000001B3) & mask64

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    seeds_per_sec = (count / (elapsed_ms / 1000.0)) if elapsed_ms > 0 else 0.0

    return {
        "start_seed": start_seed & MASK64,
        "count": count,
        "target": list(target),
        "hits_4": hits_4,
        "hits_5": hits_5,
        "hits_6": hits_6,
        "best_hits": best_hits,
        "best_seed": best_seed,
        "best_draw": best_draw,
        "checksum": f"{checksum:016x}",
        "elapsed_ms": round(elapsed_ms, 3),
        "seeds_per_sec": round(seeds_per_sec, 1),
    }


def bench_nonce() -> int:
    return 420001

