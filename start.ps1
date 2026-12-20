param([int]$Port = 8501)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$citymindPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $citymindPython)) {
    throw 'Environnement absent. Suivez les commandes d’installation du README.'
}
& $citymindPython -m streamlit run app.py --server.address 127.0.0.1 --server.port $Port
