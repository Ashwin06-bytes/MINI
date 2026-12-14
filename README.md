# FEDGUARD AI

Privacy-Preserving Federated Fraud Detection Platform powered by Flower, PyTorch, LightGBM, River, and FastAPI.

## Environment Setup (Windows 11)

Python 3.11 is required. Because Python 3.14 may be the system default, explicitly create the virtual environment with Python 3.11:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Verification

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\pytest.exe tests/test_env_smoke.py
.\.venv\Scripts\ruff.exe check src tests
```

## Project Structure

- `configs/base.yaml` — Default federated training, AURA, model, and security configuration
- `src/fedguard/` — Core backend, FL, and ML package
- `tests/` — Automated test suite
- `frontend/` — React + TypeScript + Vite FinTech dashboard

## Phase status

The implementation status is recorded in `docs/IMPLEMENTATION_STATUS.md`. A resume
handoff is maintained in `docs/COPILOT_CONTINUATION.md`.

## Run locally

```powershell
.\.venv\Scripts\python.exe -m uvicorn fedguard.backend.app:app --reload
cd frontend
npm run dev
```

Open `http://localhost:5173` for the dashboard and `http://localhost:8000/docs` for
the FastAPI OpenAPI documentation.

## Docker

Docker Desktop/WSL2 is optional during core development. When available:

```powershell
docker compose up --build
docker compose down
```

The Compose file uses PostgreSQL 16 and is a local development template, not a
production security configuration.
