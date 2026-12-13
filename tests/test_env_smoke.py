"""Phase 0 environment and configuration smoke tests."""

import importlib
import sys

import pytest

TIER1_MODULES = [
    "torch",
    "flwr",
    "sklearn",
    "lightgbm",
    "river",
    "fastapi",
    "uvicorn",
    "sqlalchemy",
    "alembic",
    "pydantic",
    "pydantic_settings",
    "yaml",
    "pandas",
    "numpy",
    "jwt",
    "passlib",
    "cryptography",
    "httpx",
    "pytest",
]


def test_python_version_is_3_11() -> None:
    """Verify the virtual environment is running Python 3.11.x."""
    assert sys.version_info[:2] == (3, 11), f"Expected Python 3.11, got {sys.version}"


@pytest.mark.parametrize("module_name", TIER1_MODULES)
def test_tier1_dependency_importable(module_name: str) -> None:
    """Verify each Tier 1 dependency imports cleanly."""
    module = importlib.import_module(module_name)
    assert module is not None


def test_fedguard_config_loads() -> None:
    """Verify fedguard package and base.yaml config load cleanly."""
    import fedguard
    from fedguard.config import get_settings, load_yaml_config

    assert fedguard.__version__ == "0.1.0"
    settings = get_settings()
    assert settings.api_port == 8000

    config = load_yaml_config()
    assert config["app"]["name"] == "FEDGUARD AI"
    assert config["federated"]["num_rounds"] == 10
    assert config["aura"]["enabled"] is True
