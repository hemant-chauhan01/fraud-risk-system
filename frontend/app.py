import time
import requests
import streamlit as st

st.set_page_config(page_title="Fraud Risk Scoring Console", layout="centered")
st.title("Fraud Risk Scoring Console")

use_mock = st.sidebar.toggle("Use Mock Mode (without backend)", value=False)
gateway_url = st.sidebar.text_input("Gateway URL", value="http://127.0.0.1:8081")

if "idem_key" not in st.session_state:
    st.session_state.idem_key = f"tx-{int(time.time() * 1000)}"
if "history" not in st.session_state:
    st.session_state.history = []

col1, col2 = st.columns(2)
with col1:
    user_id = st.text_input("User / Account ID", value="ABC123")
    receiver_id = st.text_input("Receiver / UPI ID", value="shop123@okaxis")
    amount = st.number_input("Amount (INR)", min_value=1.0, value=2500.0, step=100.0)
    merchant_category = st.selectbox(
        "Merchant Category",
        ["p2p_transfer", "groceries", "crypto", "gambling", "wire_transfer"],
    )
with col2:
    country = st.text_input("Country Code", value="IN").upper()
    device_age_days = st.number_input("Device Age (days)", min_value=0, value=120)
    tx_count_1h = st.number_input("Transactions in Last 1h", min_value=0, value=1)

def evaluate(key: str):
    payload = {
        "userId": user_id,
        "receiverId": receiver_id,
        "amount": amount,
        "merchantCategory": merchant_category,
        "country": country,
        "deviceAgeDays": int(device_age_days),
        "txCount1h": int(tx_count_1h),
    }
    started = time.perf_counter()

    if use_mock:
        reasons = []
        score = 0.08
        if receiver_id.strip().lower() in {"scam@okaxis", "fraud999@ybl", "xyz999"}:
            reasons.append("blacklisted_receiver")
            score = 0.99
        else:
            if merchant_category in {"crypto", "gambling", "wire_transfer"}:
                reasons.append("high_risk_mcc")
                score += 0.32
            if country != "IN":
                reasons.append("cross_border")
                score += 0.28
            if tx_count_1h >= 5:
                reasons.append("high_velocity_1h")
                score += 0.25
            if device_age_days < 7:
                reasons.append("new_device")
                score += 0.22
            if amount >= 25000:
                reasons.append("high_amount_inr")
                score += 0.18

        risk_score = round(min(0.99, score), 4)
        decision = (
            "BLOCK"
            if risk_score >= 0.75
            else ("REVIEW" if risk_score >= 0.40 else "APPROVE")
        )
        version = "mock-ui-v1"
    else:
        resp = requests.post(
            f"{gateway_url.rstrip('/')}/api/v1/transactions",
            json=payload,
            headers={"Idempotency-Key": key},
            timeout=3,
        )
        resp.raise_for_status()
        data = resp.json()
        risk_score = data.get("riskScore", data.get("risk_score"))
        decision = data["decision"]
        reasons = data.get("reasons", [])
        version = data.get("modelVersion", data.get("model_version", "xgb-inr-v1"))

    latency_ms = max(1, round((time.perf_counter() - started) * 1000))
    row = {
        "idempotency_key": key,
        "receiver_id": receiver_id,
        "risk_score": risk_score,
        "decision": decision,
        "reasons": ", ".join(reasons) if reasons else "none",
        "model_version": version,
        "latency_ms": latency_ms,
    }
    st.session_state.history.insert(0, row)

btn1, btn2 = st.columns(2)
with btn1:
    if st.button("Score New Transaction", type="primary", use_container_width=True):
        st.session_state.idem_key = f"tx-{int(time.time() * 1000)}"
        evaluate(st.session_state.idem_key)
with btn2:
    if st.button(
        f"Retry Same Key ({st.session_state.idem_key})", use_container_width=True
    ):
        evaluate(st.session_state.idem_key)

if st.session_state.history:
    latest = st.session_state.history[0]
    st.subheader(f"Decision: {latest['decision']}")
    st.metric("Risk Score", latest["risk_score"], f"{latest['latency_ms']} ms")
    st.write(
        f"**Reasons:** {latest['reasons']}  |  **Model:** `{latest['model_version']}`"
    )
    st.dataframe(st.session_state.history[:10], use_container_width=True)