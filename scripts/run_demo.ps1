$ErrorActionPreference = "Stop"

$pythonExe = "python"
if (Test-Path ".venv\Scripts\python.exe") {
    $pythonExe = ".venv\Scripts\python.exe"
}

& $pythonExe -m src.cli preflight
& $pythonExe scripts/generate_synthetic_demo.py
& $pythonExe -m src.cli run --config configs/demo_scan.toml --clean
& $pythonExe scripts/validate_demo_output.py

Write-Host "Demo completed successfully."
