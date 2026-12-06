<#
.SYNOPSIS
    Sao lưu cơ sở dữ liệu MySQL SocialCart ra file .sql (không in mật khẩu).

.DESCRIPTION
    Mặc định chạy mysqldump bên trong container Docker (socialcart-mysql).
    Dùng -UseLocalMysql nếu chạy MySQL cài trực tiếp trên máy.
#>
param(
    [string]$OutputDir = "backups",
    [string]$Container = "socialcart-mysql",
    [string]$Database = "socialcart_db",
    [switch]$UseLocalMysql
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = $PSScriptRoot | Split-Path -Parent
$EnvFile = Join-Path $RepoRoot ".env"

function Get-DotEnvValue([string]$Key) {
    $envVal = [Environment]::GetEnvironmentVariable($Key)
    if ($envVal) { return $envVal }
    if (-not (Test-Path $EnvFile)) { return "" }
    foreach ($line in Get-Content -LiteralPath $EnvFile -Encoding UTF8) {
        if ($line -match '^\s*#' -or $line -notmatch '=') { continue }
        $parts = $line -split '=', 2
        if ($parts[0].Trim() -eq $Key) {
            return $parts[1].Trim().Trim('"').Trim("'")
        }
    }
    return ""
}

$DbName = if ($Database) { $Database } else { Get-DotEnvValue "MYSQL_DATABASE" }
if (-not $DbName) { $DbName = "socialcart_db" }

$RootPassword = Get-DotEnvValue "MYSQL_ROOT_PASSWORD"
if (-not $RootPassword -and -not $UseLocalMysql) {
    throw "Thiếu MYSQL_ROOT_PASSWORD trong biến môi trường hoặc .env"
}

$TargetDir = if ([System.IO.Path]::IsPathRooted($OutputDir)) { $OutputDir } else { Join-Path $RepoRoot $OutputDir }
New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null

$Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupPath = Join-Path $TargetDir "socialcart_$Stamp.sql"

$previousPwd = $env:MYSQL_PWD
try {
    $env:MYSQL_PWD = $RootPassword
    if ($UseLocalMysql) {
        $DumpArgs = @("--single-transaction", "--routines", "--triggers", "--set-gtid-purged=OFF", "-h", "127.0.0.1", "-u", "root", $DbName)
        & mysqldump @DumpArgs | Out-File -FilePath $BackupPath -Encoding utf8
    } else {
        $DumpArgs = @("exec", "-e", "MYSQL_PWD=$RootPassword", $Container, "mysqldump", "--single-transaction", "--routines", "--triggers", "--set-gtid-purged=OFF", "-u", "root", $DbName)
        & docker @DumpArgs | Out-File -FilePath $BackupPath -Encoding utf8
    }
    if ($LASTEXITCODE -ne 0) {
        if (Test-Path $BackupPath) { Remove-Item $BackupPath -Force }
        throw "mysqldump thất bại với mã lỗi $LASTEXITCODE"
    }
} finally {
    $env:MYSQL_PWD = $previousPwd
}

$info = Get-Item -LiteralPath $BackupPath
if ($info.Length -le 0) {
    Remove-Item $BackupPath -Force
    throw "File sao lưu rỗng: $BackupPath"
}

Write-Host "Backup thành công: $BackupPath ($($info.Length) bytes)"
