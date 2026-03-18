# Setup virtual environment and install dependencies
# Run after Python is installed: .\setup_venv.ps1

$ErrorActionPreference = "Stop"

if (-not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..."
    python -m venv venv
}

Write-Host "Activating venv..."
& .\venv\Scripts\Activate.ps1

Write-Host "Installing requirements..."
pip install -r requirements.txt

Write-Host "Done. Venv is active. Run: python Main.py"
