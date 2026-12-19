[CmdletBinding()]
param(
    [string]$ClientId,
    [string]$TenantId = "common",
    [switch]$NoRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$EnvFile = Join-Path $ProjectRoot ".env"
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

function Read-Secret {
    param([string]$Prompt)

    $secureValue = Read-Host $Prompt -AsSecureString
    return Convert-SecureText -SecureValue $secureValue
}

function Set-EnvValue {
    param(
        [string]$Content,
        [string]$Key,
        [string]$Value
    )

    $escapedValue = $Value -replace "'", "''"
    $line = "$Key='$escapedValue'"
    if ($Content -match "(?m)^$Key=.*$") {
        return [regex]::Replace(
            $Content,
            "(?m)^$Key=.*$",
            [System.Text.RegularExpressions.MatchEvaluator]{
                param($match)
                return $line
            }
        )
    }

    if ($Content.Length -gt 0 -and -not $Content.EndsWith("`n")) {
        $Content += "`r`n"
    }
    return $Content + $line + "`r`n"
}

if ([string]::IsNullOrWhiteSpace($ClientId)) {
    $ClientId = Read-Host "ID de aplicación de Microsoft Entra"
}
if ([string]::IsNullOrWhiteSpace($ClientId)) {
    throw "El ID de aplicación es obligatorio."
}

$ClientSecret = Read-Secret "Secreto de la aplicación"
if ([string]::IsNullOrWhiteSpace($ClientSecret)) {
    throw "El secreto de la aplicación es obligatorio."
}

$TenantId = $TenantId.Trim()
if ([string]::IsNullOrWhiteSpace($TenantId)) {
    $TenantId = "common"
}

$content = ""
if (Test-Path $EnvFile) {
    $content = Get-Content $EnvFile -Raw
}

$content = Set-EnvValue -Content $content -Key "MICROSOFT_CLIENT_ID" -Value $ClientId.Trim()
$content = Set-EnvValue -Content $content -Key "MICROSOFT_CLIENT_SECRET" -Value $ClientSecret.Trim()
$content = Set-EnvValue -Content $content -Key "MICROSOFT_TENANT_ID" -Value $TenantId

[IO.File]::WriteAllText($EnvFile, $content, [Text.UTF8Encoding]::new($false))

Write-Host ""
Write-Host "Microsoft Entra ID configurado en .env." -ForegroundColor Green
Write-Host "El secreto no se muestra ni se guarda en el historial." -ForegroundColor Cyan

if ($NoRun) {
    exit 0
}

Write-Host ""
Write-Host "Iniciando Docker Compose..." -ForegroundColor Cyan
docker compose up --build
