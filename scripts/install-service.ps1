<#>
.SYNOPSIS
    Установка ITAM как службы Windows через NSSM
.DESCRIPTION
    Устанавливает NSSM (если нужно), создаёт службу Windows для автозапуска ITAM.
    Настраивает правило брандмауэра для порта 8787.
.REQUIREMENTS
    - Права администратора
    - NSSM (скачивается автоматически, если не найден)
.NOTES
    Запускать от имени администратора!
#>

$ErrorActionPreference = "Stop"

if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Error "Скрипт должен запускаться от имени администратора!"
    exit 1
}

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Definition
$ProjectRoot = Join-Path $ProjectRoot ".."
Set-Location $ProjectRoot

$ServiceName = "ITAM-Inventory"
$DisplayName = "ITAM Inventory & Vault"
$Description = "IT Asset Management system with equipment, servers, VMs and credentials vault"
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$WaitressModule = "waitress"
$AppModule = "config.wsgi:application"
$Port = 8787
$LogDir = Join-Path $ProjectRoot "logs"

# Создание директории для логов
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir | Out-Null
}

# Проверка NSSM
$NssmPath = Join-Path $env:ProgramFiles "nssm\nssm.exe"
if (-not (Test-Path $NssmPath)) {
    Write-Host "NSSM не найден, скачиваем..." -ForegroundColor Yellow
    $NssmUrl = "https://nssm.cc/release/nssm-2.24.zip"
    $TempZip = Join-Path $env:TEMP "nssm.zip"
    $TempDir = Join-Path $env:TEMP "nssm-extract"
    
    Invoke-WebRequest -Uri $NssmUrl -OutFile $TempZip
    Expand-Archive -Path $TempZip -DestinationPath $TempDir -Force
    
    $NssmSource = Join-Path $TempDir "nssm-2.24\win64\nssm.exe"
    if (-not (Test-Path $NssmSource)) {
        $NssmSource = Join-Path $TempDir "nssm-2.24\win32\nssm.exe"
    }
    
    New-Item -ItemType Directory -Path (Split-Path $NssmPath) -Force | Out-Null
    Copy-Item $NssmSource $NssmPath -Force
    
    Write-Host "NSSM установлен в $NssmPath" -ForegroundColor Green
}

# Установка службы
Write-Host "Создание службы $ServiceName..." -ForegroundColor Green

& $NssmPath install $ServiceName $VenvPython "-m waitress --listen=0.0.0.0:$Port $AppModule"
& $NssmPath set $ServiceName AppDirectory $ProjectRoot
& $NssmPath set $ServiceName DisplayName $DisplayName
& $NssmPath set $ServiceName Description $Description
& $NssmPath set $ServiceName Start SERVICE_AUTO_START
& $NssmPath set $ServiceName AppStdout (Join-Path $LogDir "itam-service-out.log")
& $NssmPath set $ServiceName AppStderr (Join-Path $LogDir "itam-service-err.log")
& $NssmPath set $ServiceName AppRotateFiles 1
& $NssmPath set $ServiceName AppRotateOnline 1
& $NssmPath set $ServiceName AppRotateSeconds 86400

# Переменные окружения для службы
& $NssmPath set $ServiceName AppEnvironmentExtra "DJANGO_SETTINGS_MODULE=config.settings"
& $NssmPath set $ServiceName AppEnvironmentExtra "PYTHONPATH=$ProjectRoot"

Write-Host "Служба создана. Запуск..." -ForegroundColor Green
& $NssmPath start $ServiceName

# Правило брандмауэра
$RuleName = "ITAM Inventory (port $Port)"
if (-not (Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName $RuleName -Direction Inbound -Protocol TCP -LocalPort $Port -Action Allow -Profile Any
    Write-Host "Правило брандмауэра добавлено для порта $Port" -ForegroundColor Green
} else {
    Write-Host "Правило брандмауэра уже существует" -ForegroundColor Cyan
}

Write-Host "`nГотово!" -ForegroundColor Green
Write-Host "Служба: $ServiceName" -ForegroundColor Cyan
Write-Host "Статус: $((Get-Service $ServiceName).Status)" -ForegroundColor Cyan
Write-Host "Логи: $LogDir" -ForegroundColor Cyan
Write-Host "`nКоманды управления:" -ForegroundColor Yellow
Write-Host "  Запуск:     nssm start $ServiceName" -ForegroundColor Gray
Write-Host "  Остановка:  nssm stop $ServiceName" -ForegroundColor Gray
Write-Host "  Перезапуск: nssm restart $ServiceName" -ForegroundColor Gray
Write-Host "  Удаление:   nssm remove $ServiceName confirm" -ForegroundColor Gray