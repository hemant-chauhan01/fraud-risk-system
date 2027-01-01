from app.schemas import ScoreRequest

def build_reasons(
    req: ScoreRequest, is_cross_border: int, is_high_risk_mcc: int
) -> list[str]:
    reasons: list[str] = []
    if is_high_risk_mcc:
        reasons.append("high_risk_mcc")
    if is_cross_border:
        reasons.append("cross_border")
    if req.tx_count_1h >= 5:
        reasons.append("high_velocity_1h")
    if req.device_age_days < 7:
        reasons.append("new_device")
    if req.amount >= 25000:
        reasons.append("high_amount_inr")
    return reasons
