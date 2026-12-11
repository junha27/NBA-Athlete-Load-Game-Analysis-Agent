from pathlib import Path
from .models import Dataset
from .sample import sample


def load(path=None):
    return Dataset.model_validate_json(Path(path).read_text(encoding="utf-8")) if path else sample()
