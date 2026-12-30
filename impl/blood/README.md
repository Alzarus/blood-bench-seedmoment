# SeedMoment - Blood 0.0.26 (`pkg/ui` GPU nativo)

Implementacao nativa em Blood 0.0.26 explorando efeitos tipados (`needs { std.sys.Clock }`), testabilidade deterministica com `provide { std.sys.Clock.Fixed }`, seguranca de memoria sem GC/lifetimes e UI nativa acelerada por GPU (`pkg/ui` + `ui.app`).

## Comandos

```powershell
blood check
blood test
blood build --release -o seedmoment.exe
.\seedmoment.exe draw --now
.\seedmoment.exe bench --start-seed 1763500000 --count 5000000 --target 7,14,23,31,42,58
.\seedmoment.exe ui
```
