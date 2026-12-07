<#>
.SYNOPSIS
    Запуск ITAM сервера через waitress на порту 8787
.DESCRIPTION
    Запускает Django приложение в продакшн-режиме через waitress.
    Использует настройки из .env файла.
.NOTES
    Требует активированного виртуального окружения .venv
#>

$ErrorActionPreference = "Stop"

# Путь к проекту
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Definition
$ProjectRoot = Join-Path $ProjectRoot ".."
Set-Location $ProjectRoot

# Активация виртуального окружения
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Error "Виртуальное окружение не найдено: $VenvPython"
    exit 1
}

# Проверка .env
$EnvFile = Join-Path $ProjectRoot ".env"
if (-not (Test-Path $EnvFile)) {
    Write-Warning "Файл .env не найден. Копирую из .env.example..."
    Copy-Item (Join-Path $ProjectRoot ".env.example") $EnvFile
}

Write-Host "Запуск ITAM сервера..." -ForegroundColor Green
Write-Host "Проект: $ProjectRoot" -ForegroundColor Cyan
Write-Host "Python: $VenvPython" -ForegroundColor Cyan

# Запуск через waitress
& $VenvPython -m waitress --listen=0.0.0.0:8787 config.wsgi:application