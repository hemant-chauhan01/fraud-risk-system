import sys
from pathlib import Path
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.main import app

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["model_version"] == "xgb-inr-v1"


def test_score_normal_inr():
    resp = client.post(
        "/score",
        json={
            "amount": 500,
            "merchant_category": "groceries",
            "country": "IN",
            "device_age_days": 300,
            "tx_count_1h": 1,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["decision"] == "APPROVE"
    assert 0.0 <= body["risk_score"] < 0.40


def test_score_high_risk():
    resp = client.post(
        "/score",
        json={
            "amount": 45000,
            "merchant_category": "crypto",
            "country": "US",
            "device_age_days": 2,
            "tx_count_1h": 7,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["decision"] == "BLOCK"
    assert "high_risk_mcc" in body["reasons"]
    assert "cross_border" in body["reasons"]