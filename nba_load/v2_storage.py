from pathlib import Path
from .v2_models import V2Data, CompareRequest
from .v2_sample import demo_data


def load_v2(path=None):
    return V2Data.model_validate_json(Path(path).read_text(encoding="utf-8")) if path else demo_data()


def load_request(path):
    return CompareRequest.model_validate_json(Path(path).read_text(encoding="utf-8"))
