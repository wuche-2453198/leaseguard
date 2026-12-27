$ErrorActionPreference = "Stop"
$appDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$launcher = Join-Path $appDirectory "start-all.mjs"

if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
  throw "Node.js is required to start LeaseGuard."
}
if (-not (Test-Path $launcher)) {
  throw "Missing launcher: $launcher"
}

Set-Location $appDirectory
& node $launcher
exit $LASTEXITCODE
