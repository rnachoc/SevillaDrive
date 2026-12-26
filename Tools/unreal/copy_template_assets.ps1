# Copia al proyecto los assets de la plantilla Vehicle de Epic, que no se publican en el repositorio.
param(
    [string]$Engine = "C:\Program Files\Epic Games\UE_5.9",
    [string]$Content = "$PSScriptRoot\..\..\SevillaDrive\Content"
)

$ErrorActionPreference = "Stop"
$shared = "$Engine\Templates\TemplateResources\Standard\Vehicles\Content"
$template = "$Engine\Templates\TP_VehicleAdv\Content\VehicleTemplate"
if (-not (Test-Path $shared) -or -not (Test-Path $template)) {
    throw "Falta la plantilla Vehicle en $Engine. Se instala desde Epic Games Launcher: Opciones > Templates and Feature Packs."
}

$folders = @(
    @("$shared\SportsCar", "Vehicles\SportsCar"),
    @("$shared\PhysicsMaterials", "Vehicles\PhysicsMaterials"),
    @("$template\Input", "VehicleTemplate\Input"),
    @("$template\Materials", "VehicleTemplate\Materials"),
    @("$template\Meshes", "VehicleTemplate\Meshes")
)
$unused = "*.FBX", "*Touch*", "IMC_SteeringWheel*", "SM_Track_10M*", "SM_Tunnel*"
foreach ($folder in $folders) {
    $target = Join-Path $Content $folder[1]
    New-Item -ItemType Directory -Force $target | Out-Null
    Copy-Item "$($folder[0])\*" $target -Recurse -Force -Exclude $unused
}
Write-Output "Assets de la plantilla copiados."
