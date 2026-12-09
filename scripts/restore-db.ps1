<#
.SYNOPSIS
    Khôi phục cơ sở dữ liệu MySQL SocialCart từ file .sql đã sao lưu.

.DESCRIPTION
    Mặc định khôi phục vào container Docker (socialcart-mysql).
    Yêu cầu -Force hoặc xác nhận thủ công trước khi ghi đè dữ liệu hiện có.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFile,
    [string]$Container = "socialcart-mysql",
    [string]$Database = "socialcart_db",
    [switch]$UseLocalMysql,
    [switch]$Force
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

$ResolvedFile = if ([System.IO.Path]::IsPathRooted($BackupFile)) { $BackupFile } else { Join-Path $RepoRoot $BackupFile }
if (-not (Test-Path -LiteralPath $ResolvedFile)) {
    throw "Không tìm thấy file sao lưu: $ResolvedFile"
}
$fileInfo = Get-Item -LiteralPath $ResolvedFile
if ($fileInfo.Length -le 0) {
    throw "File sao lưu rỗng: $ResolvedFile"
}

$DbName = if ($Database) { $Database } else { Get-DotEnvValue "MYSQL_DATABASE" }
if (-not $DbName) { $DbName = "socialcart_db" }

$RootPassword = Get-DotEnvValue "MYSQL_ROOT_PASSWORD"
if (-not $RootPassword -and -not $UseLocalMysql) {
    throw "Thiếu MYSQL_ROOT_PASSWORD trong biến môi trường hoặc .env"
}

if (-not $Force) {
    $confirm = Read-Host "Ghi đè database '$DbName' từ '$ResolvedFile'? Nhập YES để tiếp tục"
    if ($confirm -ne "YES") {
        throw "Đã hủy khôi phục."
    }
}

$previousPwd = $env:MYSQL_PWD
$previousOutputEnc = $OutputEncoding
$utf8NoBom = [System.Text.UTF8Encoding]::new($false)
try {
    $env:MYSQL_PWD = $RootPassword
    $OutputEncoding = $utf8NoBom
    $SqlBytes = [System.IO.File]::ReadAllText($ResolvedFile, [System.Text.Encoding]::UTF8).TrimStart([char]0xFEFF)
    if ($UseLocalMysql) {
        $SqlBytes | & mysql --default-character-set=utf8mb4 -h 127.0.0.1 -u root $DbName
        if ($LASTEXITCODE -ne 0) { throw "mysql restore thất bại với mã lỗi $LASTEXITCODE" }
        $tableCount = & mysql -N -s -h 127.0.0.1 -u root -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = '$DbName';"
    } else {
        $SqlBytes | & docker exec -i -e "MYSQL_PWD=$RootPassword" $Container mysql --default-character-set=utf8mb4 -u root $DbName
        if ($LASTEXITCODE -ne 0) { throw "docker mysql restore thất bại với mã lỗi $LASTEXITCODE" }
        $tableCount = & docker exec -e "MYSQL_PWD=$RootPassword" $Container mysql -N -s -u root -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = '$DbName';"
    }
    if ($LASTEXITCODE -ne 0) { throw "Không kiểm tra được số bảng sau khi khôi phục" }
} finally {
    $OutputEncoding = $previousOutputEnc
    $env:MYSQL_PWD = $previousPwd
}

Write-Host "Restore thành công vào '$DbName'. Số bảng hiện có: $tableCount"
