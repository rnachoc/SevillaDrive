# Genera el coche en Blender y lo mete en el juego. El editor de Unreal debe estar cerrado.
param(
    [string]$Engine = "C:\Program Files\Epic Games\UE_5.9",
    [string]$Blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$log = "$root\SevillaDrive\Saved\Logs\import_car_$(Get-Date -Format HHmmss).log"

& $Blender -b --factory-startup --python-exit-code 1 -P "$root\Tools\blender\build_car.py" -- --export "$root\Art\coche\unreal" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Blender ha fallado." }

$arguments = @(
    "`"$root\SevillaDrive\SevillaDrive.uproject`"", "-run=pythonscript",
    "`"-script=$root\Tools\unreal\import_car.py`"",
    "-unattended", "-nosplash", "-AllowCommandletRendering", "`"-abslog=$log`""
)
$editor = Start-Process "$Engine\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $arguments -Wait -PassThru -NoNewWindow -RedirectStandardOutput "$log.out"
if ($editor.ExitCode -ne 0 -or -not (Select-String -Quiet "Coche importado" $log)) {
    throw "La importación ha fallado. Detalles en $log"
}
Write-Output "Coche importado."
