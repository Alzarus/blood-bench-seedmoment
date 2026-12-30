"""Deterministic statistical summarizer for SeedMoment benchmark results.

Reads metrics.json (and optional effort_log.json) and produces summary_tables.md
with exact computed ratios so the comparator agent never has to do mental math.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_ROOT = REPO_ROOT / "results"


def fmt_num(val: Any, decimals: int = 2, suffix: str = "") -> str:
    if val is None:
        return "N/A"
    if isinstance(val, int):
        return f"{val:,}{suffix}"
    if isinstance(val, float):
        return f"{val:,.{decimals}f}{suffix}"
    return str(val)


def fmt_size(size_bytes: int | None) -> str:
    if size_bytes is None:
        return "N/A (interpretado)"
    if size_bytes >= 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB ({size_bytes:,} B)"
    return f"{size_bytes / 1024:.1f} KB ({size_bytes:,} B)"


def find_latest_run() -> Path:
    candidates = sorted(
        [p for p in RESULTS_ROOT.iterdir() if p.is_dir() and (p / "metrics.json").exists()],
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError("No run directory containing metrics.json found in results/")
    return candidates[0]


def generate_summary(run_dir: Path) -> Path:
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    langs: dict[str, dict[str, Any]] = metrics["languages"]

    py_rate = langs.get("python", {}).get("runtime", {}).get("seeds_per_sec_p50")
    c_rate = langs.get("c", {}).get("runtime", {}).get("seeds_per_sec_p50")

    lines: list[str] = []
    env = metrics["environment"]
    lines.append("# Resumo Estatistico Deterministico (SeedMoment v1)\n")
    lines.append(f"- **Run ID:** `{run_dir.name}`")
    lines.append(f"- **SO:** {env['os']}")
    lines.append(f"- **CPU:** {env['processor']} ({env['cpu_count_logical']} threads logicos) | **RAM:** {env['ram_total_gb']} GB")
    lines.append(
        f"- **Configuracao:** {metrics['config']['native_count']:,} seeds (nativos) / "
        f"{metrics['config']['python_count']:,} seeds (Python), "
        f"{metrics['config']['warmups']} warmups + {metrics['config']['runs']} rodadas medidas.\n"
    )

    lines.append("## 1. Performance de Execucao (Busca Reversa `bench`)\n")
    lines.append("| Linguagem | Versao | Seeds/s (p50) | Speedup vs Python | Relativo ao C | p50 interno (ms) | p95 interno (ms) | stddev (ms) | Cold Start p50 (ms) | Pico RSS (KB) | Binario |")
    lines.append("| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")

    for name, data in langs.items():
        if data.get("status") != "ok":
            lines.append(f"| {name} | {data.get('compiler_version', 'N/A')} | ERRO ({data.get('status')}) | - | - | - | - | - | - | - | - |")
            continue
        rt = data["runtime"]
        rate = rt["seeds_per_sec_p50"]
        vs_py = f"{rate / py_rate:.1f}x" if py_rate else "N/A"
        vs_c = f"{(rate / c_rate) * 100:.1f}%" if c_rate else "N/A"
        lines.append(
            f"| {name} | `{data['compiler_version']}` | {fmt_num(rate, 0)} | {vs_py} | {vs_c} | "
            f"{fmt_num(rt['internal_ms']['p50_ms'], 3)} | {fmt_num(rt['internal_ms']['p95_ms'], 3)} | "
            f"{fmt_num(rt['internal_ms']['stddev_ms'], 3)} | {fmt_num(rt['cold_start_ms']['p50_ms'], 2)} | "
            f"{fmt_num(rt['peak_rss_kb_median'], 1)} | {fmt_size(rt['binary_size_bytes'])} |"
        )

    lines.append("\n## 2. Velocidade do Loop de Desenvolvimento e IA\n")
    lines.append("| Linguagem | Clean Build Release (ms) | Incremental Check 1-linha (ms) | Incremental Test 1-linha (ms) | SLOC Core | SLOC UI | SLOC Total | Deps Diretas | Deps Transitivas |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name, data in langs.items():
        if data.get("status") != "ok":
            continue
        b = data["build"]
        c = data["code"]
        lines.append(
            f"| {name} | {fmt_num(b['clean_build_release_ms'], 1)} | {fmt_num(b['incremental_check_ms'], 1)} | "
            f"{fmt_num(b['incremental_test_ms'], 1)} | {c['sloc_core']} | {c['sloc_ui']} | {c['sloc_total']} | "
            f"{c['direct_deps']} | {c['transitive_deps']} |"
        )

    lines.append("\n## 3. UI Nativa no Windows 11 (Smoke Test + RAM Ociosa)\n")
    lines.append("| Linguagem | Toolkit UI | Abriu Janela sem Crash (2s) | RAM Ociosa UI (MB) | Observacao / Erro |")
    lines.append("| :--- | :--- | :--- | ---: | :--- |")
    for name, data in langs.items():
        if data.get("status") != "ok":
            continue
        ui = data.get("ui", {})
        ok_txt = "Sim" if ui.get("launched_ok") else f"Nao (exit={ui.get('exit_code')})"
        err_txt = (ui.get("stderr") or "-").replace("\n", " ")[:120]
        lines.append(
            f"| {name} | {data.get('ui_toolkit', 'N/A')} | {ok_txt} | {fmt_num(ui.get('idle_rss_mb'), 2)} | {err_txt} |"
        )

    effort_path = RESULTS_ROOT / "effort_log.json"
    if effort_path.exists():
        effort = json.loads(effort_path.read_text(encoding="utf-8"))
        lines.append("\n## 4. Esforco Real de Implementacao (`effort_log.json`)\n")
        lines.append("| Linguagem | Toolkit UI | UI Windows 11 | Iteracoes ate Compilar | Bloqueios / Observacoes |")
        lines.append("| :--- | :--- | :--- | ---: | :--- |")
        for name, item in effort.get("languages", {}).items():
            lines.append(
                f"| {name} | {item.get('ui_toolkit', 'N/A')} | {item.get('ui_windows_status', 'N/A')} | "
                f"{item.get('compile_iterations', 'N/A')} | {item.get('notes', '-')} |"
            )

    out_path = run_dir / "summary_tables.md"
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize SeedMoment benchmark metrics")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--latest", action="store_true")
    group.add_argument("--run-dir", type=Path)
    args = parser.parse_args()

    run_dir = find_latest_run() if args.latest else args.run_dir
    generate_summary(run_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
