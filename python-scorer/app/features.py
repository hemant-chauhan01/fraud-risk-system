import numpy as np
from app.schemas import ScoreRequest

HIGH_RISK_MCC = {"crypto", "gambling", "wire_transfer"}

def build_feature_vector(req: ScoreRequest) -> tuple[np.ndarray, int, int]:
    is_cross_border = 1 if req.country.strip().upper() != "IN" else 0
    is_high_risk_mcc = 1 if req.merchant_category.strip().lower() in HIGH_RISK_MCC else 0
    vec = np.array(
        [
            [
                float(np.log1p(req.amount)),
                float(req.device_age_days),
                float(req.tx_count_1h),
                float(is_cross_border),
                float(is_high_risk_mcc),
            ]
        ],
        dtype=np.float32,
    )
    return vec, is_cross_border, is_high_risk_mcc
