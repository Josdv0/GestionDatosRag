[CmdletBinding()]
param(
    [string]$WebhookUrl,
    [string]$WebhookSecret,
    [string]$ApiToken,
    [ValidateRange(1, 120)]
    [int]$Timeout = 10,
    [switch]$Persist,
    [switch]$NoRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

function Convert-SecureText {
    param([Security.SecureString]$SecureValue)

    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR(
        $SecureValue
    )
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    }
}

function Read-OptionalSecret {
    param([string]$Prompt)

    $secureValue = Read-Host $Prompt -AsSecureString
    return Convert-SecureText -SecureValue $secureValue
}

if ([string]::IsNullOrWhiteSpace($WebhookUrl)) {
    $WebhookUrl = $env:N8N_WEBHOOK_URL
}
if ([string]::IsNullOrWhiteSpace($WebhookUrl)) {
    $WebhookUrl = Read-Host "URL del webhook n8n"
}

$WebhookUrl = $WebhookUrl.Trim()
$uri = $null
$validUri = [Uri]::TryCreate(
    $WebhookUrl,
    [UriKind]::Absolute,
    [ref]$uri
)
if (
    -not $validUri -or
    ($uri.Scheme -notin @("http", "https")) -or
    [string]::IsNullOrWhiteSpace($uri.Host)
) {
    throw "La URL del webhook no es válida. Usa http:// o https://."
}

if ([string]::IsNullOrWhiteSpace($WebhookSecret)) {
    $WebhookSecret = $env:N8N_WEBHOOK_SECRET
}
if ([string]::IsNullOrWhiteSpace($WebhookSecret)) {
    $WebhookSecret = Read-OptionalSecret `
        "Secreto del webhook (Enter para omitir)"
}

if ([string]::IsNullOrWhiteSpace($ApiToken)) {
    $ApiToken = $env:N8N_API_TOKEN
}
if ([string]::IsNullOrWhiteSpace($ApiToken)) {
    $ApiToken = Read-OptionalSecret "Token de API n8n"
}
if ([string]::IsNullOrWhiteSpace($ApiToken)) {
    throw "El token de API n8n es obligatorio."
}

$WebhookSecret = $WebhookSecret.Trim()
$ApiToken = $ApiToken.Trim()

$env:N8N_WEBHOOK_URL = $WebhookUrl
$env:N8N_WEBHOOK_SECRET = $WebhookSecret
$env:N8N_API_TOKEN = $ApiToken
$env:N8N_TIMEOUT = "$Timeout"

if ($Persist) {
    [Environment]::SetEnvironmentVariable(
        "N8N_WEBHOOK_URL",
        $WebhookUrl,
        [EnvironmentVariableTarget]::User
    )
    [Environment]::SetEnvironmentVariable(
        "N8N_WEBHOOK_SECRET",
        $WebhookSecret,
        [EnvironmentVariableTarget]::User
    )
    [Environment]::SetEnvironmentVariable(
        "N8N_API_TOKEN",
        $ApiToken,
        [EnvironmentVariableTarget]::User
    )
    [Environment]::SetEnvironmentVariable(
        "N8N_TIMEOUT",
        "$Timeout",
        [EnvironmentVariableTarget]::User
    )
}

Write-Host ""
Write-Host "Configuracion n8n preparada." -ForegroundColor Green
Write-Host "Webhook: $WebhookUrl"
Write-Host (
    "Secreto webhook: " +
    $(if ($WebhookSecret) { "configurado" } else { "no configurado" })
)
Write-Host "Token API: configurado"
Write-Host "Tiempo de espera: $Timeout segundos"
if ($Persist) {
    Write-Host "Configuracion guardada para el usuario actual." -ForegroundColor Cyan
}

if ($NoRun) {
    exit 0
}

Write-Host ""
Write-Host "Comprobando el proyecto Django..." -ForegroundColor Cyan
python manage.py check
if ($LASTEXITCODE -ne 0) {
    throw "Django no pudo iniciar correctamente."
}

Write-Host ""
Write-Host "Iniciando servidor en http://127.0.0.1:8000/" -ForegroundColor Cyan
python manage.py runserver
