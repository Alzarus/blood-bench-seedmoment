param(
    [ValidateSet("release", "debug", "check", "test")]
    [string]$Mode = "release"
)
$ErrorActionPreference = "Stop"

$zigDir = Get-ChildItem "$env:LOCALAPPDATA\zig" -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'zig-*' } | Select-Object -First 1
if ($zigDir) {
    $env:PATH = "$($zigDir.FullName);$env:PATH"
}
$env:ZIG_GLOBAL_CACHE_DIR = "$env:LOCALAPPDATA\zig-cache"
$env:ZIG_LOCAL_CACHE_DIR = Join-Path $PSScriptRoot ".zig-cache"

$binDir = Join-Path $PSScriptRoot "bin"
New-Item -ItemType Directory -Force -Path $binDir | Out-Null

$commonFlags = @("-std=c11", "-Wall", "-Wextra", "-Isrc")
$raylibDir = Join-Path $PSScriptRoot "vendor\raylib"
$hasRaylib = Test-Path (Join-Path $raylibDir "include\raylib.h")
$uiFlags = @()
$uiLibs = @()
if ($hasRaylib) {
    $uiFlags += @("-DHAVE_RAYLIB=1", "-I$raylibDir\include")
    $uiLibs += @("$raylibDir\lib\libraylib.a", "-lopengl32", "-lgdi32", "-lwinmm")
} else {
    $uiLibs += @("-luser32", "-lgdi32", "-lcomctl32")
}

switch ($Mode) {
    "check" {
        & zig cc @commonFlags @uiFlags -O0 -c src/core.c -o (Join-Path $binDir "core_chk.obj")
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & zig cc @commonFlags @uiFlags -O0 -c src/main.c -o (Join-Path $binDir "main_chk.obj")
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & zig cc @commonFlags @uiFlags -O0 -c src/ui.c -o (Join-Path $binDir "ui_chk.obj")
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    "test" {
        $testExe = Join-Path $binDir "test_golden.exe"
        & zig cc @commonFlags -O2 src/core.c tests/test_golden.c -o $testExe
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & $testExe
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    "debug" {
        $exe = Join-Path $binDir "seedmoment_debug.exe"
        & zig cc @commonFlags @uiFlags -O0 -g src/core.c src/ui.c src/main.c @uiLibs -o $exe
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    "release" {
        $exe = Join-Path $binDir "seedmoment.exe"
        & zig cc @commonFlags @uiFlags -O3 -s src/core.c src/ui.c src/main.c @uiLibs -o $exe
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
}
