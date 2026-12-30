# PROGRESS.md

## Estado Atual

- **Status:** Benchmark oficial `official-v1` concluido com 5/5 linguagens validadas bit-a-bit contra `spec/golden.json`, UI nativa verificada no Windows 11 (`ui_ok=True` nas 5) e relatorio especializado emitido em `results/official-v1/REPORT.md`.

## Marcos Concluidos

1. Repositorio inicializado com `pctl-kit` (paridade `claude-code` + `antigravity`, `pctl doctor` verde).
2. Especificacao canonica `docs/spec-seedmoment.md` e oracle deterministico `spec/golden.json` (46 sorteios + 2 buscas reversas).
3. Toolchains instaladas e registradas em `docs/environment-setup.md` (Blood 0.0.26 + LLVM 23.1.7, Rust 1.101.0, Zig 0.17.1, C11 via `zig cc`, Python 3.13 via `uv`, raylib 6.2).
4. Implementacoes concluidas em `impl/python`, `impl/blood`, `impl/rust`, `impl/zig` e `impl/c`, todas com nucleo deterministico, CLI (`draw --seed`, `draw --now`, `bench`) e UI desktop nativa (`ui`).
5. Harness automatizado (`harness/run_bench.py`, `harness/summarize.py`) e skill `benchmark-comparator` sincronizada via `pctl sync`.
6. Bateria oficial executada (`results/official-v1/metrics.json`, `results/official-v1/summary_tables.md`, `results/official-v1/REPORT.md`).

## Proximos Passos Opcionais

- Capturar screenshots manuais das 5 janelas em `results/official-v1/screenshots/` ao testar interativamente `ui` em cada linguagem.
- Otimizar o laco quente do Blood (`[u8; 6]` ou eliminacao de bounds checks) em uma rodada `official-v2` para medir o impacto direto no throughput frente a Rust/Zig/C.
- Reexecutar em um projeto maior (ex.: 20k+ SLOC) para estressar a curva de escalabilidade do `blood check` incremental versus `cargo check`.
