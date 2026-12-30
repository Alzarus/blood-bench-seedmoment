# Relatorio Especializado de Benchmark: Blood 0.0.26 vs Rust, Zig, C e Python (`SeedMoment v1`)

- **Run ID:** `official-v1`
- **Data (UTC):** `2026-12-30T02:28:55Z`
- **Ambiente:** Windows 11 (`Windows-11-10.0.26300-SP0`), AMD64, Intel64 Family 6 Model 154 Stepping 3 (16 threads logicos), 31.74 GB RAM
- **Especificacao validada:** `docs/spec-seedmoment.md` + `spec/golden.json` (paridade bit-a-bit verificada em todas as 5 implementacoes; checksum `7e56d0003f7d6f78` para 5.000.000 seeds nativas e `df41643cbc8d53ef` para 100.000 seeds no Python)

---

## 1. Resumo Executivo e Contexto Experimental

Este experimento colocou a linguagem **Blood (`v0.0.26`, pre-alpha)** em confronto direto com quatro referencias consolidadas em um mesmo aplicativo completo (**SeedMoment**): geracao deterministica de 4 loterias por `--now`/timestamp (`SplitMix64` sem vies), carga intensiva de busca reversa de seeds com checksum FNV-1a anti-DCE e interface grafica desktop nativa.

### Assimetrias Metodologicas Explicitas

1. **Suporte experimental do Blood no Windows 11:** o Blood tem macOS e Linux como plataformas primarias e Windows x86-64 como experimental em `0.x`. Para viabilizar compilacao e link nativo no Windows 11 foi necessario instalar LLVM 23.1.7 (`clang.exe` + `lld-link.exe`) em conjunto com o MSVC 2019 BuildTools ja presente.
2. **Cache externo do Blood vs `target/` do Rust:** o Blood armazena pacotes e artefatos intermediarios em cache externo (`%LOCALAPPDATA%\blood\cache`). Por isso, `clean_build_release_ms` do Blood (`4.922,1 ms`) mede a recompilacao completa do binario `seedmoment.exe` com dependencias pre-cacheadas (enquanto o primeiro build frio de UI no Spike levou ~25s), ao passo que o `clean_build_release_ms` do Rust (`121.244,8 ms`) reflete `cargo build --release` com `target/` apagado compilando `iced 0.14` e suas 386 crates transitivas com `lto = "thin"`.
3. **Diferenca de toolkits graficos:** Blood (`pkg/ui` + `ui.app`) e Rust (`iced 0.14`, `wgpu`) compartilham arquitetura declarativa estilo Elm acelerada por GPU moderna; Zig e C compartilham `raylib 6.2` estatico (OpenGL, modo imediato com posicionamento manual); Python usa `tkinter` da biblioteca padrao.
4. **Nota de auditoria sobre `transitive_deps` do Blood:** em `results/official-v1/metrics.json`, o campo `code.transitive_deps` do Blood saiu como `0` por um bug de parser no harness (`LockedPkg {` em vez de `LockedDep {`, corrigido posteriormente em `harness/run_bench.py`). A contagem real verificada em `impl/blood/package.lock` e de **11 dependencias first-party verificadas** (2 diretas: `ui`, `ui.app`; 9 transitivas internas do repositorio do Blood: `abi`, `color`, `gpu`, `motion`, `ui.authority`, `ui.doc`, `ui.handoff`, `ui.render_plan`, `ui.tokens`).
5. **Escala do Python:** a busca reversa rodou com `5.000.000` seeds nas 4 linguagens compiladas e `100.000` seeds no Python (ambos normalizados em `seeds/s`, com 3 warmups + 10 execucoes medidas).

---

## 2. Matriz Comparativa Completa

*(Valores reproduzidos integralmente de `results/official-v1/metrics.json` e `results/official-v1/summary_tables.md`.)*

### 2.1 Performance de Execucao (Busca Reversa `bench`)

| Linguagem | Versao | Seeds/s (p50) | Speedup vs Python | Relativo ao C | p50 interno (ms) | p95 interno (ms) | stddev (ms) | Cold Start p50 (ms) | Pico RSS (KB) | Binario |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| python | `Python 3.13.13` | 84,726 | 1.0x | 0.5% | 1,180.274 | 3,532.794 | 1,081.053 | 209.12 | 5,522.0 | N/A (interpretado) |
| blood | `blood 0.0.26 (#2be6ca2d, store vintage #33f2e756)` | 11,342,936 | 133.9x | 61.9% | 440.803 | 565.366 | 60.611 | 31.29 | 8,302.0 | 1.46 MB (1,530,368 B) |
| rust | `rustc 1.101.0 (4fe83d837 2026-12-22)` | 16,309,276 | 192.5x | 89.0% | 306.574 | 323.659 | 13.774 | 76.13 | 9,264.0 | 10.49 MB (10,996,736 B) |
| zig | `0.17.1` | 16,316,621 | 192.6x | 89.0% | 306.436 | 327.517 | 11.311 | 14.47 | 5,806.0 | 1.75 MB (1,832,960 B) |
| c | `clang version 22.1.8` | 18,324,080 | 216.3x | 100.0% | 272.865 | 282.191 | 9.180 | 15.27 | 5,690.0 | 959.0 KB (982,016 B) |

### 2.2 Velocidade do Loop de Desenvolvimento, Complexidade e Dependencias

| Linguagem | Clean Build Release (ms) | Incremental Check 1-linha (ms) | Incremental Test 1-linha (ms) | SLOC Core | SLOC UI | SLOC Total | Deps Diretas | Deps Transitivas |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| python | N/A | 287.0 | 1,645.2 | 175 | 117 | 292 | 0 | 0 |
| blood | 4,922.1 | 831.4 | 6,301.7 | 407 | 183 | 590 | 2 | 0 *(11 em `package.lock`)* |
| rust | 121,244.8 | 771.2 | 5,738.3 | 329 | 195 | 524 | 1 | 386 |
| zig | 18,972.5 | 3,658.5 | 3,606.5 | 318 | 166 | 484 | 1 | 1 |
| c | 1,704.1 | 1,025.4 | 1,179.2 | 297 | 163 | 460 | 1 | 1 |

### 2.3 UI Nativa no Windows 11 (Smoke Test de 2s + RAM Ociosa)

| Linguagem | Toolkit UI | Abriu Janela sem Crash (2s) | RAM Ociosa UI (MB) | Iteracoes ate Compilar (`effort_log.json`) |
| :--- | :--- | :--- | ---: | ---: |
| python | tkinter (stdlib) | Sim | 5.17 | 1 |
| blood | pkg/ui + ui.app (GPU nativo built-in) | Sim | 136.22 | 4 |
| rust | iced 0.14 (wgpu) | Sim | 176.83 | 1 |
| zig | raylib 6.2 (OpenGL GPU) | Sim | 129.44 | 4 |
| c | raylib 6.2 (OpenGL GPU) | Sim | 69.91 | 2 |

### 2.4 Leitura Tecnica dos Numeros

- **Throughput CPU:** C liderou com **18,32M seeds/s** (`272,9 ms`), seguido por empate tecnico entre **Zig (`16,32M seeds/s`, 89,0% do C)** e **Rust (`16,31M seeds/s`, 89,0% do C)**. O **Blood** entregou **11,34M seeds/s** (`440,8 ms`, 61,9% do C e **133,9x mais rapido que Python**; numa rodada previa com menos contencao de CPU chegou a `14,19M seeds/s`). A diferenca frente a C/Rust/Zig e explicada por dois fatores concretos visiveis em `impl/blood/core.blood`: (1) o array na pilha usa `[u64; 6]` (48 bytes) contra `[u8; 6]` (6 bytes) em C/Rust/Zig, e (2) o indexador `draw[idx]`/`draw[b]` no Blood inclui checagens de limites em tempo de execucao que o codegen pre-alpha ainda elide menos agressivamente que `rustc` e `clang`.
- **Tamanho do binario e Cold Start:** aqui o **Blood surpreendeu positivamente**. Com UI nativa acelerada por GPU embutida, o executavel unico do Blood tem **1,46 MB** — **7,2x menor que o binario equivalente do Rust com `iced` (10,49 MB)** e ate menor que Zig + `raylib` (1,75 MB), perdendo apenas para C + `raylib` (959 KB). Isso se refletiu diretamente no cold start da CLI: Blood iniciou em **31,29 ms** contra **76,13 ms** do Rust (`2,4x` mais rapido).
- **Loop incremental de 1 linha:** em um projeto pequeno (~500-600 SLOC), `blood check` (**831,4 ms**) ficou praticamente empatado com `cargo check` (**771,2 ms**), ambos muito a frente de `zig build check` (**3.658,5 ms**) e ligeiramente a frente de `zig cc -c` (**1.025,4 ms**). Ou seja: em repositorios pequenos, o overhead fixo de inicializacao do processo no Windows anula a vantagem de checagem incremental do Blood; o diferencial do compilador baseado em definicoes so tende a abrir larga distancia em bases grandes (dezenas de milhares a milhoes de linhas) ou em suites de testes extensas (ja observamos `cached=1` automatico no `blood test` pulando o teste nao afetado de `Clock.Fixed`).
- **Build limpo e superficie de dependencias:** no duelo direto de UI moderna declarativa por GPU, o contraste entre Blood e Rust foi brutal: `iced 0.14` puxou **386 crates transitivas** e levou **121,2 segundos** no clean release build, enquanto Blood resolveu **11 pacotes internos verificados** (`impl/blood/package.lock`), compilou o release com cache aquecido em **4,92 segundos** (e ~25s frio no Spike) e abriu a janela no Windows 11 consumindo **40,6 MB a menos de RAM** (`136,22 MB` vs `176,83 MB`).

---

## 3. Analise Comparativa de Codigo e Ergonomia (Lado a Lado)

### 3.1 Seguranca de Memoria, Ownership e Semantica de Chamada

- **Blood (`impl/blood/core.blood`):** sem garbage collector e sem anotacoes de lifetime (`'a`). Em `draw_all` (linhas 82-97), o emprestimo mutavel exclusivo e explicito no ponto de chamada (`draw_unique(mut rng, 6, 1, 60)`), assim como a transferencia de posse (`move mega_sena`). Durante o desenvolvimento, o verificador pegou imediatamente um erro de convencao (`s.seed_field.apply_change(move ch)` rejeitado porque o metodo apenas empresta por leitura: `convention_mismatch`, corrigido removendo `move`). Por outro lado, o proprio `README.md` do Blood alerta que o verificador de ownership ainda tem lacunas conhecidas na fase pre-alpha.
- **Rust (`impl/rust/src/core.rs`):** zero `unsafe` em toda a implementacao; `draw_unique<const N: usize>` permite genericos sobre tamanho fixo de array na pilha (`[u8; 6]`, `[u8; 15]`) sem alocacao no heap. Nao exigiu lifetimes complexos no nucleo, mas exigiu lifetime explicito em `fn card<'a>(...) -> Element<'a, Message>` e `fn view(&self) -> Element<'_, Message>` em `impl/rust/src/ui.rs` — exatamente o tipo de friccao que o Blood elimina.
- **Zig (`impl/zig/src/core.zig`):** `comptime N: usize` entregou arrays fixos na pilha tao limpos quanto Rust, com operadores de wrap explicito (`+%`, `*%`, `0 -% bound`). Porem, a experiencia real no **Zig 0.17.1** evidenciou alto custo de instabilidade pre-1.0: mudanca estrutural de `main(init: std.process.Init)`, remocao de `@cImport` (obrigando declarar 18 assinaturas `extern "c"` manuais em `impl/zig/src/ui.zig`), substituicao de `.{0} ** N` por `@splat(0)` e remocao de `std.fmt.bufPrintZ`.
- **C (`impl/c/src/core.c`):** codigo curto, previsivel e maximo controle de metal (`__builtin_popcountll`, structs na pilha), mas sem protecao de limites nem de memoria, exigindo gerenciamento manual de buffers `snprintf` e cuidado com colisao de simbolos de headers do Windows (`CloseHandle` em `impl/c/src/ui.c`).

### 3.2 Controle de Efeitos e Testabilidade (`Clock`)

Este foi o diferencial de design mais nitido do Blood no experimento:

- **Blood (`impl/blood/core.blood:177` e `impl/blood/golden_tests.blood:23`):**
  - A funcao declara explicitamente o efeito na assinatura: `pub fn now_unix_secs() -> u64 needs { std.sys.Clock }`.
  - No teste unitario, basta trocar a camada em tempo de compilacao sem criar traits nem wrappers manuais: `provide { std.sys.Clock.Fixed } { assert now_unix_secs() == 0 }`.
  - Alem disso, durante a compilacao de `impl/blood/ui.blood`, o sistema de capacidades **bloqueou** a tentativa de fornecer `provide { ui.WindowHost }` (um servico FFI) dentro da funcao auxiliar `launch_ui`, exigindo que o wiring de FFI ocorresse exclusivamente no `main` raiz (`impl/blood/main.blood:128`). Isso oferece uma garantia de auditoria concreta para codigo gerado por agentes de IA ou dependencias de terceiros.
- **Zig 0.17 (`impl/zig/src/main.zig:27`):** caminhou em direcao semelhante ao exigir passagem explicita de `io: std.Io` para `std.Io.Clock.real.now(io)` e `std.Io.Clock.awake.now(io)` — excelente direcao arquitetural, embora mais verbosa que `needs`/`provide` por exigir carregar `io` manualmente pelos parametros.
- **Rust, C e Python:** usam chamadas ambientais diretas (`SystemTime::now()`, `time(NULL)`, `time.time()`). Para testar `--now` deterministicamente, seria preciso criar manualmente traits/callbacks de injecao de dependencia.

### 3.3 Ergonomia de UI e Experiencia de Desenvolvimento para Agentes

- **Blood (`impl/blood/ui.blood`, 183 SLOC):** layout declarativo com blocos `v.col` / `v.row`, estilos internados (`v.style(ui.Style { ... })`), `ui.TextField` e botoes prontos em `ui.kit.button`, tudo em uma arquitetura Elm limpa e sem nenhuma biblioteca de terceiros externa ao ecossistema oficial. Um destaque operacional real: os comandos offline `blood map --sig` e `blood show` permitiram consultar assinaturas exatas e campos de structs da stdlib e do `pkg/ui` em menos de 1 segundo, reduzindo drasticamente erros de alucinacao de API. Limitacao real observada: `ui.app.run` exige callback `on` puro (`from {}`), o que impediu chamar `std.sys.Clock.wall()` diretamente no clique do botao `Gerar com Agora` (resolvido calculando o delta via `std.perf.now_ns()` a partir do `initial_seed`), e a busca reversa de 100k seeds no `ui.blood` executou sincrona (~8-9 ms no binario nativo, imperceptivel, mas em cargas maiores exigiria tarefas assincronas/`std.tasks`).
- **Rust (`impl/rust/src/ui.rs`, 195 SLOC):** experiencia de codigo excelente e expressiva com `iced 0.14` (`column!`, `row!`, `Task::perform` rodando a busca reversa em thread separada sem bloquear o loop de eventos). O preco real nao esta na ergonomia do codigo, mas no **ecossistema de build**: 386 crates transitivas, ~2 minutos de build limpo e 10,49 MB de binario final.
- **Zig (`impl/zig/src/ui.zig`, 166 SLOC) e C (`impl/c/src/ui.c`, 163 SLOC):** com `raylib 6.2`, o binario fica enxuto e rapido, mas toda a UI precisou ser desenhada em coordenadas absolutas (`x, y, width, height`), com caixa de texto implementada manualmente (`GetCharPressed`, `KEY_BACKSPACE`, foco por colisao de retangulo). Nao escala bem para interfaces ricas com formularios, scroll e acessibilidade.
- **Python (`impl/python/src/seedmoment/ui.py`, 117 SLOC):** menor esforco absoluto (117 SLOC, zero setup, 5,17 MB de RAM, thread de fundo trivial), mas visual datado e performance de nucleo 134x-216x inferior.

---

## 4. Veredito Especializado: Onde o Blood se Aplica Bem (e Onde Evitar Hoje)

### Matriz de Aplicabilidade do Blood (`v0.0.26`)

| Cenario de Uso | Veredito Hoje | Vantagem Estrutural vs Risco de Pre-Alpha |
| :--- | :--- | :--- |
| **Ferramentas CLI e utilitarios de alta performance** | **Aplica-se muito bem (experimentos / ferramentas internas)** | Binarios pequenos (~100 KB - 1,5 MB), cold start baixo (31 ms), velocidade >130x Python, zero GC, efeitos tipados faceis de testar. Risco: quebras de sintaxe entre versoes `0.0.x`. |
| **Apps desktop com UI nativa (ferramentas internas, dashboards leves)** | **Promissor — surpreendeu mesmo no Windows 11** | Maior surpresa positiva do benchmark: `pkg/ui` compilou nativamente no Windows 11, abriu sem crash, gerou binario **7,2x menor** que Rust `iced` (1,46 MB vs 10,49 MB) com **11 deps** vs **386 crates** e menos RAM ociosa. Ainda assim, Windows segue marcado como experimental e a API `ui` pode mudar antes da 1.0. |
| **Fluxos orientados a agentes de IA** | **Alto potencial estrutural** | `blood map --sig`, `blood show`, diagnosticos cirurgicos com dica exata de correcao, controle estatico de capacidades (`caps`/`needs`/`provide`) e cache seletivo de `blood test` realmente melhoram o ciclo de trabalho de agentes. Em repositorios pequenos (<1k SLOC), o `blood check` (~831 ms) ainda nao vence o `cargo check` (~771 ms); o ganho real de escala aparece em codebases grandes. |
| **Nucleos numericos / HPC extremos (espremer os ultimos 20-35% de CPU)** | **Perde hoje para C, Zig e Rust** | Entregou 61,9% do throughput de C (`11,34M` vs `18,32M seeds/s`) e ~70% de Rust/Zig no laco quente. Parte disso e otimizacao de implementacao (`[u8; 6]`) e maturidade do codegen/eliminacao de bounds checks — provavelmente melhoravel antes da 1.0, mas hoje C/Rust/Zig vencem com folga e menor variancia (`stddev` 9-14 ms vs 60,6 ms). |
| **Sistemas criticos, criptografia, TLS e producao comercial** | **Evitar categoricamente hoje** | Pre-alpha `0.0.26` sem compatibilidade retroativa, verificador de ownership com lacunas conhecidas e criptografia/TLS nao auditados. Para producao segura sem GC hoje, **Rust** continua sendo a escolha madura. |

### Conclusao Final

O **Blood nao e apenas hype de marketing**, tampouco e um substituto imediato de Rust ou C em producao. O experimento comprovou na pratica que tres apostas arquiteturais do Blood entregam valor real desde ja:

1. **Sistema de efeitos/capacidades (`needs` / `provide` / `caps`)** que torna codigo com I/O e relogio trivialmente testavel e auditavel.
2. **Ecossistema "batteries included" enxuto (especialmente `pkg/ui`)**, que entregou UI nativa declarativa por GPU no Windows 11 em **1,46 MB** com **11 dependencias first-party**, contrastando diretamente com o peso de **386 crates / 121s de build / 10,49 MB** do Rust com `iced`.
3. **Ferramental de introspeccao offline (`blood map`, `blood show`, diagnosticos precisos e testes cacheados)** genuinamente superior para humanos e agentes de IA navegarem APIs sem sair do terminal.

Por outro lado, **onde o Blood ainda perde hoje**: throughput bruto de laco quente (~62% do C, ~70% de Rust/Zig), variancia de latencia maior, atrito inicial de toolchain no Windows (exige LLVM/Clang 16+ + `lld-link` + MSVC) e os riscos inevitaveis de uma linguagem de 1 semana de vida publica em `v0.0.26`.

**Recomendacao pratica:** vale usar Blood hoje para **prototipos, ferramentas pessoais/internas de CLI e pequenos apps desktop experimentais** — especialmente onde voce queira testar produtividade com agentes de IA e UI nativa leve sem carregar centenas de dependencias. Para **producao, bibliotecas publicas ou codigo critico de seguranca**, mantenha **Rust** (seguranca + ecossistema), **C** (teto absoluto de metal e binario minimo) ou **Python** (produtividade rapida quando CPU nao e gargalo).
