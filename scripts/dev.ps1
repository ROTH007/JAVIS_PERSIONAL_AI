# Windows equivalents of the Makefile targets.
# Usage: .\scripts\dev.ps1 <target>   e.g. .\scripts\dev.ps1 dev-fake
param([Parameter(Mandatory = $true)][string]$Target)

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"

switch ($Target) {
    "install"    { Push-Location $Backend; uv sync; Pop-Location }
    "dev"        { Push-Location $Backend; uv run flask --app archon.app:create_app run --host 127.0.0.1 --port 5000; Pop-Location }
    "dev-fake"   { Push-Location $Backend; $env:ARCHON_PROVIDER_OVERRIDE = "fake"; uv run flask --app archon.app:create_app run --host 127.0.0.1 --port 5000; Pop-Location }
    "test"       { Push-Location $Backend; uv run pytest; Pop-Location }
    "lint"       { Push-Location $Backend; uv run ruff check .; Pop-Location }
    "typecheck"  { Push-Location $Backend; uv run mypy archon; Pop-Location }
    "db-up"      { docker compose up -d db }
    "db-down"    { docker compose down }
    "db-migrate" { Push-Location $Backend; uv run alembic upgrade head; Pop-Location }
    "fe-install" { Push-Location $Frontend; npm install; Pop-Location }
    "fe-dev"     { Push-Location $Frontend; npm run dev; Pop-Location }
    "fe-build"   { Push-Location $Frontend; npm run build; Pop-Location }
    "fe-test"    { Push-Location $Frontend; npm run test; Pop-Location }
    default      { Write-Error "Unknown target: $Target" }
}
