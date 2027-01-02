# Instala MPFB y sus paquetes de MakeHuman en Art/mpfb/user, sin tocar la configuración de Blender del usuario.
# Los cuatro zip se descargan antes a la carpeta indicada; ver Tools/geo/FUENTES.md.
param([Parameter(Mandatory)][string]$Downloads)

$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..\..')
$env:BLENDER_USER_RESOURCES = Join-Path $root 'Art\mpfb\user'
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'

$addon = Get-ChildItem $Downloads -Filter 'mpfb*.zip' | Select-Object -First 1
if (-not $addon) { throw "Falta el zip de MPFB en $Downloads" }
& $blender --command extension install-file -r user_default -e $addon.FullName
if ($LASTEXITCODE) { throw 'Blender no pudo instalar MPFB' }

$data = Join-Path $env:BLENDER_USER_RESOURCES 'extensions\.user\user_default\mpfb\data'
New-Item -ItemType Directory -Force $data | Out-Null
foreach ($pack in 'makehuman_system_assets_cc0.zip', 'shirts01_cc0.zip', 'pants01_cc0.zip') {
    Expand-Archive (Join-Path $Downloads $pack) $data -Force
}
