from fastapi import FastAPI
from app.explainer import build_reasons
from app.features import build_feature_vector
from app.model_loader import load_model
from app.schemas import ScoreRequest, ScoreResponse

app = FastAPI(title="Fraud Risk Scorer")
model, model_version = load_model()

@app.get("/health")
def health():
    return {"status": "ok", "model_version": model_version}

@app.post("/score", response_model=ScoreResponse)
def score(req: ScoreRequest):
    vec, is_cross_border, is_high_risk_mcc = build_feature_vector(req)
    risk_score = round(float(model.predict_proba(vec)[0, 1]), 4)
    decision = (
        "BLOCK"
        if risk_score >= 0.75
        else ("REVIEW" if risk_score >= 0.40 else "APPROVE")
    )
    reasons = build_reasons(req, is_cross_border, is_high_risk_mcc)
    return ScoreResponse(
        risk_score=risk_score,
        decision=decision,
        model_version=model_version,
        reasons=reasons,
    )
