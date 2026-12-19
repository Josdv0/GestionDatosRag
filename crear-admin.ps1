[CmdletBinding()]
param(
    [string]$Username,
    [string]$Email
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

function Read-HiddenText {
    param([string]$Prompt)

    $secureValue = Read-Host $Prompt -AsSecureString
    return Convert-SecureText -SecureValue $secureValue
}

if ([string]::IsNullOrWhiteSpace($Username)) {
    $Username = Read-Host "Nombre de usuario"
}
if ([string]::IsNullOrWhiteSpace($Username)) {
    throw "El nombre de usuario es obligatorio."
}

if ([string]::IsNullOrWhiteSpace($Email)) {
    $Email = Read-Host "Correo electrónico"
}

$Password = Read-HiddenText "Contraseña"
$PasswordConfirmation = Read-HiddenText "Confirma la contraseña"

if ([string]::IsNullOrWhiteSpace($Password)) {
    throw "La contraseña es obligatoria."
}
if ($Password -cne $PasswordConfirmation) {
    throw "Las contraseñas no coinciden."
}

$env:LOCAL_ADMIN_USERNAME = $Username.Trim()
$env:LOCAL_ADMIN_EMAIL = $Email.Trim()
$env:LOCAL_ADMIN_PASSWORD = $Password

try {
    python manage.py shell -c @"
from django.contrib.auth.models import User
import os

username = os.environ['LOCAL_ADMIN_USERNAME']
email = os.environ['LOCAL_ADMIN_EMAIL']
password = os.environ['LOCAL_ADMIN_PASSWORD']
user, created = User.objects.get_or_create(username=username)
user.email = email
user.is_staff = True
user.is_superuser = True
user.set_password(password)
user.save()
print(('Creado' if created else 'Actualizado') + ': ' + username)
"@
    if ($LASTEXITCODE -ne 0) {
        throw "No se pudo crear el usuario local."
    }
}
finally {
    Remove-Item Env:\LOCAL_ADMIN_USERNAME -ErrorAction SilentlyContinue
    Remove-Item Env:\LOCAL_ADMIN_EMAIL -ErrorAction SilentlyContinue
    Remove-Item Env:\LOCAL_ADMIN_PASSWORD -ErrorAction SilentlyContinue
}

Write-Host ""
Write-Host "Usuario local listo." -ForegroundColor Green
Write-Host "Ahora abre http://127.0.0.1:8000/accounts/login/ y usa esas credenciales."
