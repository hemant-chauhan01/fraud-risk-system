from pydantic import BaseModel, Field

class ScoreRequest(BaseModel):
    amount: float = Field(..., gt=0)
    merchant_category: str
    country: str = Field(..., min_length=2, max_length=8)
    device_age_days: int = Field(..., ge=0)
    tx_count_1h: int = Field(..., ge=0)

class ScoreResponse(BaseModel):
    risk_score: float
    decision: str
    model_version: str
    reasons: list[str]
