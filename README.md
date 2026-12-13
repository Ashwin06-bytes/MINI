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
