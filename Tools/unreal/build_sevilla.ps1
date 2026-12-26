# Regenera el mapa de Sevilla: datos y mallas. El editor de Unreal debe estar cerrado.
param([string]$Engine = "C:\Program Files\Epic Games\UE_5.9")

$ErrorActionPreference = "Stop"
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$log = "$root\SevillaDrive\Saved\Logs\build_sevilla.log"

Push-Location "$root\Tools\geo"
try {
    & .\.venv\Scripts\python.exe -m sevilla_geo.build
    if ($LASTEXITCODE -ne 0) { throw "El pipeline de datos ha fallado." }
}
finally { Pop-Location }

$arguments = @(
    "`"$root\SevillaDrive\SevillaDrive.uproject`"", "-run=pythonscript",
    "`"-script=$root\Tools\unreal\build_sevilla.py`"",
    "-unattended", "-nosplash", "-AllowCommandletRendering", "`"-abslog=$log`""
)
$editor = Start-Process "$Engine\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $arguments -Wait -PassThru -NoNewWindow -RedirectStandardOutput "$log.out"
if ($editor.ExitCode -ne 0 -or -not (Select-String -Quiet "Mapa de Sevilla generado" $log)) {
    throw "La importación ha fallado. Detalles en $log"
}
Write-Output "Mapa de Sevilla generado."
