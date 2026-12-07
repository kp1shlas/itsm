<#>
.SYNOPSIS
    Резервное копирование базы данных SQLite
.DESCRIPTION
    Создаёт копию базы данных через VACUUM INTO с ротацией старых копий.
    Предупреждает о необходимости отдельного сохранения FIELD_ENCRYPTION_KEY.
#>

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Definition
$ProjectRoot = Join-Path $ProjectRoot ".."
Set-Location $ProjectRoot

$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$KeepCount = 30

if ($args.Count -gt 0) {
    $KeepCount = [int]$args[0]
}

Write-Host "Создание резервной копии базы данных..." -ForegroundColor Green
& $VenvPython manage.py backup_db --keep $KeepCount

Write-Host "`nВАЖНО: Не забудьте отдельно сохранить FIELD_ENCRYPTION_KEY из .env файла!" -ForegroundColor Red
Write-Host "Без ключа шифрования пароли в резервной копии восстановить невозможно." -ForegroundColor Red