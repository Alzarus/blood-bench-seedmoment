# SeedMoment - Zig 0.17.1 (`raylib 6.2`)

Implementacao nativa em Zig 0.17.1 (usando `std.process.Init` e `std.Io.Clock` explicito) linkada estaticamente com o mesmo `libraylib.a` usado na implementacao C.

## Comandos

```powershell
zig build test
zig build -Doptimize=ReleaseFast
.\zig-out\bin\seedmoment.exe draw --now
.\zig-out\bin\seedmoment.exe bench --start-seed 1763500000 --count 5000000 --target 7,14,23,31,42,58
.\zig-out\bin\seedmoment.exe ui
```
