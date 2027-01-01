import json
from pathlib import Path
import numpy as np
import xgboost as xgb
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

FEATURES = [
    "log_amount_inr",
    "device_age_days",
    "tx_count_1h",
    "is_cross_border",
    "is_high_risk_mcc",
]
ARTIFACTS = Path(__file__).parent / "artifacts"
ARTIFACTS.mkdir(parents=True, exist_ok=True)

rng = np.random.default_rng(42)
n = 6000
amount_inr = rng.lognormal(mean=7.2, sigma=1.25, size=n)
device_age_days = rng.integers(0, 800, n)
tx_count_1h = rng.poisson(1.4, n)
is_cross_border = rng.binomial(1, 0.12, n)
is_high_risk_mcc = rng.binomial(1, 0.10, n)

log_amount = np.log1p(amount_inr)
X = np.column_stack(
    [log_amount, device_age_days, tx_count_1h, is_cross_border, is_high_risk_mcc]
)

logit = (
    -8.5
    + 0.55 * log_amount
    - 0.004 * device_age_days
    + 0.45 * tx_count_1h
    + 1.8 * is_cross_border
    + 2.0 * is_high_risk_mcc
)
probs = 1 / (1 + np.exp(-logit))
y = rng.binomial(1, probs)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)
model = xgb.XGBClassifier(
    n_estimators=120,
    max_depth=4,
    learning_rate=0.08,
    eval_metric="logloss",
    random_state=42,
)
model.fit(X_train, y_train)
auc = roc_auc_score(y_test, model.predict_proba(X_test)[:, 1])
print(f"ROC-AUC: {auc:.4f}")

model.save_model(ARTIFACTS / "model.json")
(ARTIFACTS / "feature_config.json").write_text(
    json.dumps({"model_version": "xgb-inr-v1", "features": FEATURES}, indent=2)
)
