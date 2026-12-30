# SeedMoment - C (C11 via `zig cc` + `raylib 6.2`)

Implementacao nativa em C11 compilada com `zig cc -O3` (backend LLVM), usando `raylib 6.2` para UI acelerada por GPU (OpenGL).

## Comandos

```powershell
.\build.ps1 -Mode test
.\build.ps1 -Mode release
.\bin\seedmoment.exe draw --now
.\bin\seedmoment.exe bench --start-seed 1763500000 --count 5000000 --target 7,14,23,31,42,58
.\bin\seedmoment.exe ui
```
