# Resumo Estatistico Deterministico (SeedMoment v1)

- **Run ID:** `official-v1`
- **SO:** Windows-11-10.0.26300-SP0
- **CPU:** Intel64 Family 6 Model 154 Stepping 3, GenuineIntel (16 threads logicos) | **RAM:** 31.74 GB
- **Configuracao:** 5,000,000 seeds (nativos) / 100,000 seeds (Python), 3 warmups + 10 rodadas medidas.

## 1. Performance de Execucao (Busca Reversa `bench`)

| Linguagem | Versao | Seeds/s (p50) | Speedup vs Python | Relativo ao C | p50 interno (ms) | p95 interno (ms) | stddev (ms) | Cold Start p50 (ms) | Pico RSS (KB) | Binario |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| python | `Python 3.13.13` | 84,726 | 1.0x | 0.5% | 1,180.274 | 3,532.794 | 1,081.053 | 209.12 | 5,522.0 | N/A (interpretado) |
| blood | `blood 0.0.26 (#2be6ca2d, store vintage #33f2e756)` | 11,342,936 | 133.9x | 61.9% | 440.803 | 565.366 | 60.611 | 31.29 | 8,302.0 | 1.46 MB (1,530,368 B) |
| rust | `rustc 1.101.0 (4fe83d837 2026-12-22)` | 16,309,276 | 192.5x | 89.0% | 306.574 | 323.659 | 13.774 | 76.13 | 9,264.0 | 10.49 MB (10,996,736 B) |
| zig | `0.17.1` | 16,316,621 | 192.6x | 89.0% | 306.436 | 327.517 | 11.311 | 14.47 | 5,806.0 | 1.75 MB (1,832,960 B) |
| c | `clang version 22.1.8` | 18,324,080 | 216.3x | 100.0% | 272.865 | 282.191 | 9.180 | 15.27 | 5,690.0 | 959.0 KB (982,016 B) |

## 2. Velocidade do Loop de Desenvolvimento e IA

| Linguagem | Clean Build Release (ms) | Incremental Check 1-linha (ms) | Incremental Test 1-linha (ms) | SLOC Core | SLOC UI | SLOC Total | Deps Diretas | Deps Transitivas |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| python | N/A | 287.0 | 1,645.2 | 175 | 117 | 292 | 0 | 0 |
| blood | 4,922.1 | 831.4 | 6,301.7 | 407 | 183 | 590 | 2 | 0 |
| rust | 121,244.8 | 771.2 | 5,738.3 | 329 | 195 | 524 | 1 | 386 |
| zig | 18,972.5 | 3,658.5 | 3,606.5 | 318 | 166 | 484 | 1 | 1 |
| c | 1,704.1 | 1,025.4 | 1,179.2 | 297 | 163 | 460 | 1 | 1 |

## 3. UI Nativa no Windows 11 (Smoke Test + RAM Ociosa)

| Linguagem | Toolkit UI | Abriu Janela sem Crash (2s) | RAM Ociosa UI (MB) | Observacao / Erro |
| :--- | :--- | :--- | ---: | :--- |
| python | tkinter (stdlib) | Sim | 5.17 | - |
| blood | pkg/ui + ui.app (GPU nativo built-in) | Sim | 136.22 | - |
| rust | iced 0.14 (wgpu) | Sim | 176.83 | - |
| zig | raylib 6.2 (OpenGL GPU) | Sim | 129.44 | - |
| c | raylib 6.2 (OpenGL GPU) | Sim | 69.91 | - |

## 4. Esforco Real de Implementacao (`effort_log.json`)

| Linguagem | Toolkit UI | UI Windows 11 | Iteracoes ate Compilar | Bloqueios / Observacoes |
| :--- | :--- | :--- | ---: | :--- |
| python | tkinter (stdlib) | Nativo imediato (zero setup) | 1 | Passou de primeira nos 46 casos golden e bench; busca reversa em thread separada no tkinter com ~130 linhas de UI. |
| blood | pkg/ui + ui.app (GPU nativo built-in) | Compilou nativamente no Windows 11 (1,46 MB); ver smoke test em metrics.json | 4 | Core e layout inteiro de ui.blood passaram no primeiro blood check. 3 iteracoes pontuais com diagnosticos cirurgicos: (1) sintaxe de closure sem parenteses, (2) try com 2 erros em Option + std.bytes.of_str + provide ui.WindowHost exigido no main raiz por seguranca de capacidades, (3) let _ = apply_change(ch) sem move. Teste deterministico com Clock.Fixed funcionou nativamente e blood test reaproveitou cache automaticamente. Ferramentas offline blood map --sig e blood show eliminaram adivinhacao de API. |
| rust | iced 0.14.0 (GPU wgpu, arquitetura Elm) | Compilou nativamente no Windows 11 (ver smoke test em metrics.json) | 1 | Passou de primeira nos testes golden e cargo check sem nenhum aviso e sem unsafe. Arquitetura Elm do iced 0.14 (Task::perform com thread de fundo) espelha bem pkg/ui do Blood, mas exige grafo massivo de dependencias externas. |
| zig | raylib 6.2 (OpenGL GPU, static link) | Compilou nativamente no Windows 11 (1,75 MB; ver smoke test em metrics.json) | 4 | Zig 0.17.1 mudou main para std.process.Init + std.Io.Clock explicito, removeu @cImport (exigiu declaracoes extern "c" manuais para 18 funcoes da raylib), trocou .{0} ** N por @splat(0) e removeu std.fmt.bufPrintZ. Core passou de primeira; UI exigiu 3 ajustes de sintaxe/API 0.17 e layout manual em coordenadas absolutas. |
| c | raylib 6.2 (OpenGL GPU, static link via zig cc) | Compilou nativamente no Windows 11 (958 KB; ver smoke test em metrics.json) | 2 | Nucleo C11 passou de primeira nos 46 casos golden e checksum. Apenas 1 ajuste de header em ui.c para evitar colisao de simbolos entre windows.h e raylib.h (declarando CloseHandle direto para a thread _beginthreadex). Layout UI inteiramente manual por coordenadas, mas menor binario compilado de todos. |
