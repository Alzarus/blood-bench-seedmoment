# Especificacao Canonica: SeedMoment v1

Este documento e a fonte unica de verdade para todas as implementacoes em `impl/{blood,rust,zig,c,python}/`.
Qualquer divergencia na saida de `draw` ou `bench` frente a `spec/golden.json` invalida a implementacao para o benchmark.

## 1. PRNG Canonico (`SplitMix64`)

Todas as linguagens devem usar aritmetica inteira sem sinal de 64 bits (`u64`) com wrap-around modular (`mod 2^64`):

```text
struct SplitMix64 {
    state: u64
}

fn new(seed: u64) -> SplitMix64:
    return SplitMix64 { state: seed }

fn next_u64(rng) -> u64:
    rng.state = wrapping_add(rng.state, 0x9E3779B97F4A7C15)
    z = rng.state
    z = wrapping_mul(z ^ (z >> 30), 0xBF58476D1CE4E5B9)
    z = wrapping_mul(z ^ (z >> 27), 0x94D049BB133111EB)
    return z ^ (z >> 31)
```

### Amostragem Uniforme Sem Vies (`next_bound`)

Para `bound > 0`, retorna inteiro uniforme em `[0, bound)`:

```text
fn next_bound(rng, bound: u64) -> u64:
    threshold = wrapping_sub(0, bound) % bound
    loop:
        r = next_u64(rng)
        if r >= threshold:
            return r % bound
```

## 2. Regras de Sorteio (`draw_unique` e 4 Modalidades)

```text
fn draw_unique(rng, count: usize, min_val: u64, max_val: u64) -> [u64]:
    span = max_val - min_val + 1
    chosen = []
    while len(chosen) < count:
        v = min_val + next_bound(rng, span)
        if v not in chosen:
            chosen.append(v)
    sort_ascending(chosen)
    return chosen
```

Nota de otimizacao permitida: implementacoes podem usar bitmask de `u64` (`used_mask & (1 << v)`) para checar unicidade em O(1) e array fixo na pilha, desde que consumam exatamente a mesma sequencia de chamadas `next_bound` e retornem os valores ordenados crescentemente.

### Ordem Exata de Geracao para uma Seed `s: u64`

A partir de uma unica instancia `rng = SplitMix64::new(s)`:

1. `mega_sena` = `draw_unique(rng, 6, 1, 60)`
2. `dupla_sena` = `draw_unique(rng, 6, 1, 50)`
3. `lucky_month_idx` = `next_bound(rng, 12)` mapeado em `["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"]`
4. `dia_de_sorte` = `draw_unique(rng, 7, 1, 30)`
5. `loto_facil` = `draw_unique(rng, 15, 1, 25)`

## 3. Carga de Busca Reversa (`bench`)

Entrada: `start_seed: u64`, `count: u64`, `target: [u64; 6]` (6 dezenas unicas em `1..=60`).

Algoritmo:
- Inicialize `checksum: u64 = 0xCBF29CE484222325` (FNV-1a 64-bit offset basis).
- Inicialize `hits_4 = 0`, `hits_5 = 0`, `hits_6 = 0`, `best_hits = 0`, `best_seed = start_seed`, `best_draw = [0; 6]`.
- Para `i` de `0` ate `count - 1`:
  - `s = wrapping_add(start_seed, i)`
  - `rng = SplitMix64::new(s)`
  - `draw = draw_unique(rng, 6, 1, 60)`
  - Conte `m` = numero de dezenas em comum entre `draw` e `target`.
  - Se `m >= 4`: `hits_4 += 1`
  - Se `m >= 5`: `hits_5 += 1`
  - Se `m == 6`: `hits_6 += 1`
  - Se `m > best_hits` (ou `i == 0`): atualize `best_hits = m`, `best_seed = s`, `best_draw = draw`.
  - Para cada `n` em `draw` (ja ordenado crescentemente):
    - `checksum = checksum ^ n`
    - `checksum = wrapping_mul(checksum, 0x100000001B3)`
- Formate `checksum` como hexadecimal minusculo de 16 digitos (zero-padded).

## 4. Contrato de CLI

Todas as implementacoes devem aceitar exatamente os subcomandos:

1. `draw --seed <u64>`
   Saida JSON em uma unica linha no `stdout`:
   ```json
   {"seed":1763500000,"mega_sena":[...],"dupla_sena":[...],"dia_de_sorte":[...],"lucky_month":"Mar","loto_facil":[...]}
   ```
2. `draw --now`
   Le o tempo Unix atual em segundos inteiros (`u64`) via relogio do sistema e imprime o mesmo JSON acima contendo o campo `seed` utilizado.
3. `bench --start-seed <u64> --count <u64> --target 7,14,23,31,42,58`
   Saida JSON em uma unica linha no `stdout`:
   ```json
   {"start_seed":1763500000,"count":10000,"target":[7,14,23,31,42,58],"hits_4":12,"hits_5":0,"hits_6":0,"best_hits":4,"best_seed":1763500123,"best_draw":[...],"checksum":"0123456789abcdef","elapsed_ms":1.234}
   ```
4. `ui`
   Abre a interface grafica desktop nativa.

## 5. Contrato de UI Enxuta

Cada implementacao deve exibir em uma janela desktop (~900x640):
- Titulo `SeedMoment` + identificacao da linguagem e toolkit de UI.
- Controles superiores: campo de seed numerica, botao `Gerar` e botao `Gerar com Agora (now)`.
- Grade com os 4 jogos sorteados (Mega-Sena, Dupla-Sena, Dia de Sorte + mes da sorte, Lotofacil).
- Painel de Busca Reversa: botao `Buscar 100.000 seeds` (alvo fixo `7,14,23,31,42,58` a partir da seed atual) exibindo tempo decorrido (`ms`), taxa (`seeds/s`), contagem de quadras/quinas/senas e a melhor combinacao encontrada.
