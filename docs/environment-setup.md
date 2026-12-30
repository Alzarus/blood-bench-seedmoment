# Ambiente Experimental (`official-v1`)

## Hardware e Sistema Operacional

- **SO:** Windows 11 (`Windows-11-10.0.26300-SP0`, AMD64)
- **CPU:** Intel64 Family 6 Model 154 Stepping 3 (`GenuineIntel`), 16 threads logicos
- **RAM:** 31.74 GB

## Toolchains Instaladas e Versoes Exatas

| Ferramenta | Versao | Caminho Local |
| :--- | :--- | :--- |
| Blood | `blood 0.0.26 (#2be6ca2d, store vintage #33f2e756)` | `C:\Users\pedro\.blood\bin\blood.exe` |
| LLVM / Clang (backend C/linker do Blood) | `clang 23.1.7` + `lld-link 23.1.7` (`x86_64-pc-windows-msvc`) | `%LOCALAPPDATA%\llvm\clang+llvm-23.1.7-x86_64-pc-windows-msvc\bin` |
| MSVC Build Tools | Visual Studio 2019 BuildTools | `C:\Program Files (x86)\Microsoft Visual Studio\2019\BuildTools\VC\Tools\MSVC` |
| Rust | `rustc 1.101.0 (4fe83d837 2026-12-22)` / `cargo 1.101.0` | `C:\Users\pedro\.cargo\bin` |
| Zig | `0.17.1` (`zig cc` = `clang version 22.1.8`) | `%LOCALAPPDATA%\zig\zig-x86_64-windows-0.17.1` (cache em `%LOCALAPPDATA%\zig-cache`) |
| Python (`uv`) | `Python 3.13.13` (gerenciado via `uv`) | `impl/python/.venv` e `harness/.venv` |
| raylib (C e Zig) | `raylib 6.2` (`win64_mingw-w64`, link estatico `libraylib.a`) | `impl/c/vendor/raylib` |
| pctl-kit | local (`D:\projetos\pctl-kit`) | `node D:\projetos\pctl-kit\bin\pctl.mjs` |
