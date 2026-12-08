param(
    [string]$PythonPath = ".\.venv\Scripts\python.exe"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

if (-not (Test-Path $PythonPath)) {
    throw "Python was not found at '$PythonPath'. Pass -PythonPath with the build environment interpreter."
}

& $PythonPath -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) {
    throw "Installing build requirements failed."
}

$distRoot = Join-Path $root "dist"
$appDist = Join-Path $distRoot "VisualInspectionApp"
if (Test-Path $appDist) {
    Remove-Item $appDist -Recurse -Force
}
$specPath = Join-Path $root "VisualInspectionApp.spec"
if (Test-Path $specPath) {
    Remove-Item $specPath -Force
}

& $PythonPath -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --onedir `
    --name VisualInspectionApp `
    --collect-data ultralytics `
    --hidden-import ultralytics.nn.tasks `
    --collect-submodules ultralytics.nn.modules `
    --collect-submodules ultralytics.utils.callbacks `
    main.py
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed."
}

foreach ($folder in @("config", "recipes", "captured", "YOLOv8-Eggs-Fertile-And-Infertile-main")) {
    Copy-Item (Join-Path $root $folder) -Destination $appDist -Recurse -Force
}

foreach ($folder in @("logs")) {
    New-Item -ItemType Directory -Path (Join-Path $appDist $folder) -Force | Out-Null
}

Write-Host "Build ready: $(Join-Path $appDist 'VisualInspectionApp.exe')"