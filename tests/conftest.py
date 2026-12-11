"""Keep test databases and temporary files inside the workspace."""
from pathlib import Path
from uuid import uuid4
import pytest


@pytest.fixture
def tmp_path():
    path=Path(__file__).resolve().parents[1]/"work"/"test-runs"/uuid4().hex
    path.mkdir(parents=True)
    return path


@pytest.fixture(autouse=True)
def isolate_plan_database(tmp_path,monkeypatch):
    monkeypatch.setenv("NBA_PLAN_DB",str(tmp_path/"isolated.sqlite3"))
