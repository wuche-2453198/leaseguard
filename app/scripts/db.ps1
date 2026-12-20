param(
  [Parameter(Position = 0)]
  [ValidateSet("init", "start", "stop", "status", "migrate", "backup")]
  [string]$Action = "status"
)

$ErrorActionPreference = "Stop"
# 默认放在 %LOCALAPPDATA%\LeaseGuard；Windows 用户名含中文时 PostgreSQL 16 的 initdb 会因二进制路径含非 ASCII 字符失败，
# 可用 LEASE_GUARD_HOME 指定纯 ASCII 目录（例如 C:\LeaseGuard）。
$leaseRoot = if ($env:LEASE_GUARD_HOME) { $env:LEASE_GUARD_HOME } else { Join-Path $env:LOCALAPPDATA "LeaseGuard" }
$pgBin = Join-Path $leaseRoot "pgsql-16\bin"
$pgData = Join-Path $leaseRoot "data\pg16"
$logDir = Join-Path $leaseRoot "logs"
$backupDir = Join-Path $leaseRoot "backups"
$port = 55432
$backendDir = (Resolve-Path (Join-Path $PSScriptRoot "..\backend")).Path
$envFile = Join-Path $backendDir ".env.local"
$appDir = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

function Read-EnvFile {
  $values = @{}
  if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
      if ($_ -match "^([^#=]+)=(.*)$") {
        $values[$Matches[1]] = $Matches[2]
      }
    }
  }
  return $values
}

function New-Secret([int]$Bytes = 24) {
  $buffer = New-Object byte[] $Bytes
  $generator = [Security.Cryptography.RNGCryptoServiceProvider]::Create()
  try {
    $generator.GetBytes($buffer)
  } finally {
    $generator.Dispose()
  }
  return ([BitConverter]::ToString($buffer)).Replace("-", "").ToLowerInvariant()
}

function Invoke-Psql([string]$Password, [string]$Database, [string]$Sql) {
  $previous = $env:PGPASSWORD
  try {
    $env:PGPASSWORD = $Password
    & (Join-Path $pgBin "psql.exe") -h 127.0.0.1 -p $port -U postgres -d $Database -v ON_ERROR_STOP=1 -tAc $Sql
    if ($LASTEXITCODE -ne 0) { throw "psql failed" }
  } finally {
    $env:PGPASSWORD = $previous
  }
}

function Ensure-Running {
  if (-not (Test-Path (Join-Path $pgData "PG_VERSION"))) {
    throw "PostgreSQL is not initialized. Run: npm run db:init"
  }
  $ready = & (Join-Path $pgBin "pg_isready.exe") -h 127.0.0.1 -p $port -q
  if ($LASTEXITCODE -ne 0) {
    & (Join-Path $pgBin "pg_ctl.exe") -D $pgData -l (Join-Path $logDir "postgres.log") -o "-p $port" start
    if ($LASTEXITCODE -ne 0) { throw "Unable to start PostgreSQL" }
  }
}

New-Item -ItemType Directory -Force -Path $leaseRoot, $logDir, $backupDir | Out-Null

switch ($Action) {
  "init" {
    if (-not (Test-Path (Join-Path $pgBin "initdb.exe"))) {
      throw "PostgreSQL 16 is not installed at $pgBin"
    }
    if (-not (Test-Path $envFile)) {
      $adminPassword = New-Secret
      $appPassword = New-Secret
      $appSecret = New-Secret 32
      @(
        "DATABASE_URL=postgresql+psycopg://leaseguard_app:$appPassword@127.0.0.1:${port}/leaseguard_dev"
        "TEST_DATABASE_URL=postgresql+psycopg://leaseguard_app:$appPassword@127.0.0.1:${port}/leaseguard_test"
        "POSTGRES_ADMIN_PASSWORD=$adminPassword"
        "APP_SECRET=$appSecret"
        "ENVIRONMENT=development"
        "APP_ORIGIN=http://127.0.0.1:5173"
        "PGPASSWORD=$appPassword"
      ) | Set-Content -Encoding ASCII $envFile
    }
    $envValues = Read-EnvFile
    if (-not (Test-Path (Join-Path $pgData "PG_VERSION"))) {
      $passwordFile = Join-Path $env:TEMP ("leaseguard-pg-" + [guid]::NewGuid().ToString("N") + ".txt")
      try {
        Set-Content -NoNewline -Encoding ASCII -Path $passwordFile -Value $envValues["POSTGRES_ADMIN_PASSWORD"]
        & (Join-Path $pgBin "initdb.exe") -D $pgData -U postgres --pwfile=$passwordFile --auth-host=scram-sha-256 --auth-local=scram-sha-256 --encoding=UTF8 --locale=C
        if ($LASTEXITCODE -ne 0) { throw "initdb failed" }
      } finally {
        Remove-Item -LiteralPath $passwordFile -Force -ErrorAction SilentlyContinue
      }
      Add-Content -Encoding ASCII (Join-Path $pgData "postgresql.conf") @"

listen_addresses = '127.0.0.1'
port = $port
password_encryption = 'scram-sha-256'
"@
    }
    & (Join-Path $pgBin "pg_ctl.exe") -D $pgData -l (Join-Path $logDir "postgres.log") -o "-p $port" start
    if ($LASTEXITCODE -ne 0) { throw "PostgreSQL start failed" }
    $admin = $envValues["POSTGRES_ADMIN_PASSWORD"]
    $app = $envValues["PGPASSWORD"]
    $roleExists = Invoke-Psql $admin "postgres" "SELECT 1 FROM pg_roles WHERE rolname='leaseguard_app'"
    if (-not ($roleExists -match "1")) {
      Invoke-Psql $admin "postgres" "CREATE ROLE leaseguard_app LOGIN PASSWORD '$app' NOSUPERUSER NOCREATEDB NOCREATEROLE"
    }
    foreach ($database in @("leaseguard_dev", "leaseguard_test")) {
      $exists = Invoke-Psql $admin "postgres" "SELECT 1 FROM pg_database WHERE datname='$database'"
      if (-not ($exists -match "1")) {
        Invoke-Psql $admin "postgres" "CREATE DATABASE $database OWNER leaseguard_app"
      }
    }
    Write-Output "PostgreSQL initialized on 127.0.0.1:$port"
    Write-Output "Local environment file: $envFile"
  }
  "start" {
    Ensure-Running
    Write-Output "PostgreSQL is running on 127.0.0.1:$port"
  }
  "stop" {
    if (Test-Path (Join-Path $pgData "postmaster.pid")) {
      & (Join-Path $pgBin "pg_ctl.exe") -D $pgData stop -m fast
      if ($LASTEXITCODE -ne 0) { throw "PostgreSQL stop failed" }
    }
    Write-Output "PostgreSQL stopped"
  }
  "status" {
    & (Join-Path $pgBin "pg_isready.exe") -h 127.0.0.1 -p $port
    exit $LASTEXITCODE
  }
  "migrate" {
    Ensure-Running
    $python = Join-Path $backendDir ".venv\Scripts\python.exe"
    if (-not (Test-Path $python)) { throw "Backend virtual environment is missing. Run backend setup first." }
    Push-Location $backendDir
    try {
      & $python -m alembic upgrade head
      if ($LASTEXITCODE -ne 0) { throw "Database migration failed" }
    } finally {
      Pop-Location
    }
  }
  "backup" {
    Ensure-Running
    $envValues = Read-EnvFile
    $file = Join-Path $backupDir ("leaseguard-" + (Get-Date -Format "yyyyMMdd-HHmmss") + ".sql")
    $previous = $env:PGPASSWORD
    try {
      $env:PGPASSWORD = $envValues["PGPASSWORD"]
      & (Join-Path $pgBin "pg_dump.exe") -h 127.0.0.1 -p $port -U leaseguard_app -d leaseguard_dev --format=plain --file=$file
      if ($LASTEXITCODE -ne 0) { throw "Backup failed" }
      Write-Output "Backup written to $file"
    } finally {
      $env:PGPASSWORD = $previous
    }
  }
}
