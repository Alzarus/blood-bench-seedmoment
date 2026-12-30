# SeedMoment - Rust (`iced 0.14`)

Implementacao nativa em Rust sem `unsafe`, usando `iced 0.14` (GPU `wgpu`, arquitetura Elm) para comparacao direta com `pkg/ui` do Blood.

## Comandos

```powershell
cargo test
cargo build --release
.\target\release\seedmoment.exe draw --now
.\target\release\seedmoment.exe bench --start-seed 1763500000 --count 5000000 --target 7,14,23,31,42,58
.\target\release\seedmoment.exe ui
```
