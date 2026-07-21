# Run the FastAPI backend on port 8088 (8000 is held by Docker on this machine)
$ErrorActionPreference = "Stop"
if (-not (Test-Path .venv)) {
    python -m venv .venv
}
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8088 --reload
