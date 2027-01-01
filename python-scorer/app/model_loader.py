import json
from pathlib import Path
import xgboost as xgb

ARTIFACTS = Path(__file__).resolve().parent.parent / "training" / "artifacts"

def load_model() -> tuple[xgb.XGBClassifier, str]:
    cfg = json.loads((ARTIFACTS / "feature_config.json").read_text())
    model = xgb.XGBClassifier()
    model.load_model(ARTIFACTS / "model.json")
    return model, cfg["model_version"]
