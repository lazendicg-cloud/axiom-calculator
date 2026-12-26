param(
    [switch]$SkipTests
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $projectRoot

if (-not $SkipTests) {
    Write-Host 'Running the test suite...'
    python -m unittest discover -s tests
    if ($LASTEXITCODE -ne 0) {
        throw 'Tests failed; the executable was not built.'
    }
}

$appOutput = Join-Path $projectRoot 'dist\AxiomCalculator'
$legacyOneFile = Join-Path $projectRoot 'dist\AxiomCalculator.exe'
if (Test-Path -LiteralPath $appOutput) {
    Remove-Item -LiteralPath $appOutput -Recurse -Force
}
if (Test-Path -LiteralPath $legacyOneFile) {
    Remove-Item -LiteralPath $legacyOneFile -Force
}

Write-Host 'Building dist\AxiomCalculator\AxiomCalculator.exe ...'
python -m PyInstaller `
    --noconfirm `
    --clean `
    --onedir `
    --windowed `
    --name AxiomCalculator `
    --icon (Join-Path $projectRoot 'assets\axiom.ico') `
    --add-data ((Join-Path $projectRoot 'assets') + ';assets') `
    --version-file (Join-Path $projectRoot 'packaging\version_info.txt') `
    --distpath (Join-Path $projectRoot 'dist') `
    --workpath (Join-Path $projectRoot 'build\pyinstaller') `
    --specpath (Join-Path $projectRoot 'build') `
    (Join-Path $projectRoot 'axiom_calculator.py')

if ($LASTEXITCODE -ne 0) {
    throw 'PyInstaller failed.'
}

if (Test-Path (Join-Path $projectRoot 'README.md')) {
    Copy-Item -LiteralPath (Join-Path $projectRoot 'README.md') `
        -Destination (Join-Path $appOutput 'README.md') -Force
}
if (Test-Path (Join-Path $projectRoot 'screenshots')) {
    Copy-Item -LiteralPath (Join-Path $projectRoot 'screenshots') `
        -Destination (Join-Path $appOutput 'screenshots') -Recurse -Force
}

$exe = Get-Item -LiteralPath (Join-Path $appOutput 'AxiomCalculator.exe')
$zipPath = Join-Path $projectRoot 'dist\AxiomCalculator-1.0.0-windows-x64.zip'
if (Test-Path -LiteralPath $zipPath) {
    Remove-Item -LiteralPath $zipPath -Force
}
Write-Host 'Creating the portable ZIP...'
Compress-Archive -LiteralPath $appOutput -DestinationPath $zipPath -CompressionLevel Optimal
Write-Host ("Built {0} ({1:N1} MB)" -f $exe.FullName, ($exe.Length / 1MB))
Write-Host ("Packaged {0}" -f $zipPath)
