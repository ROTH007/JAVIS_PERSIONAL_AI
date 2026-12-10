# Windows equivalents of the Makefile targets.  Usage: .\scripts\dev.ps1 <target>
param(
    [Parameter(Position = 0)]
    [ValidateSet("dev", "dev-backend", "dev-frontend", "test", "lint", "db-up", "db-migrate")]
    [string]$Target = "dev"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

function Assert-Ok { if ($LASTEXITCODE -ne 0) { throw "command failed with exit code $LASTEXITCODE" } }

# Prefer uv on PATH; fall back to the pip-installed module.
function Invoke-Uv {
    if (Get-Command uv -ErrorAction SilentlyContinue) { & uv @args } else { & py -3.12 -m uv @args }
    Assert-Ok
}

function Invoke-In([string]$Dir, [scriptblock]$Block) {
    Push-Location (Join-Path $root $Dir)
    try { & $Block } finally { Pop-Location }
}

switch ($Target) {
    "dev" {
        Start-Process powershell -ArgumentList "-NoExit", "-File", "`"$PSCommandPath`"", "dev-backend"
        Invoke-In "frontend" { npm run dev }
    }
    "dev-backend"  { Invoke-In "backend" { Invoke-Uv run python -m archon } }
    "dev-frontend" { Invoke-In "frontend" { npm run dev } }
    "test" {
        Invoke-In "backend" { Invoke-Uv run pytest }
        Invoke-In "frontend" { npm run test; Assert-Ok }
    }
    "lint" {
        Invoke-In "backend" {
            Invoke-Uv run ruff check .
            Invoke-Uv run mypy archon
            Invoke-Uv run lint-imports
        }
        Invoke-In "frontend" { npm run typecheck; Assert-Ok }
    }
    "db-up"      { Invoke-In "." { docker compose up -d db; Assert-Ok } }
    "db-migrate" { Invoke-In "backend" { Invoke-Uv run alembic upgrade head } }
}
