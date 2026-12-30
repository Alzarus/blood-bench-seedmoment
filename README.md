# blood-bench-seedmoment

Suite de benchmark multi-linguagem para avaliar a linguagem **Blood** (`anomalyco/blood`) frente a **Rust**, **Zig**, **C** e **Python** em um mesmo aplicativo completo (**SeedMoment**):

1. **Nucleo deterministico (`draw`)**: sorteio de 4 modalidades (Mega-Sena, Dupla-Sena, Dia de Sorte e Lotofacil) a partir de `--now` (relogio do sistema) ou `--seed <u64>`, usando PRNG canonico `SplitMix64` com paridade bit-a-bit validada por `spec/golden.json`.
2. **Carga de busca reversa (`bench`)**: varredura intensiva de milhoes de seeds consecutivas com contagem de quadras/quinas/senas e checksum FNV-1a 64-bit anti-DCE.
3. **Interface grafica nativa (`ui`)**: aplicativo desktop enxuto em cada linguagem (`pkg/ui` no Blood, `iced` em Rust, `raylib` em Zig e C, `tkinter` em Python).
4. **Agente comparador (`benchmark-comparator`)**: skill sincronizada via `pctl-kit` que consome a telemetria objetiva e o codigo-fonte para emitir relatorio tecnico e veredito de aplicabilidade do Blood.

## Estrutura

- `docs/spec-seedmoment.md`: contrato tecnico unico
- `spec/`: gerador e oracle `golden.json`
- `impl/`: implementacoes em `blood`, `rust`, `zig`, `c` e `python`
- `harness/`: automacao de benchmark e agregacao estatistica
- `results/`: dados brutos, tabelas, screenshots e relatorio final
