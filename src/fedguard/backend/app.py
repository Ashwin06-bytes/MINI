"""FEDGUARD FastAPI application with versioned API and SQLite startup."""

from __future__ import annotations

import time
from datetime import UTC, datetime
from threading import Lock

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from fedguard import __version__
from fedguard.backend.schemas import (
    AuraParameters,
    BankNetworkData,
    BankNode,
    CommandOverviewData,
    FraudScoreRequest,
    FraudScoreResponse,
    HealthStatus,
    TrainingConsoleData,
)
from fedguard.db.repositories import seed_demo_data
from fedguard.db.session import get_session_factory, init_db

app = FastAPI(
    title="FEDGUARD AI",
    version=__version__,
    description="Privacy-preserving federated fraud detection API",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Authorization", "Content-Type"],
)

started_at = time.monotonic()
state_lock = Lock()
training_status = "idle"
current_round = 0
total_rounds = 10
aura_params = AuraParameters(
    strategy="AURA-Adaptive",
    drift_threshold=0.25,
    reputation_decay=0.25,
    local_epochs=3,
    learning_rate=0.001,
    min_clients_per_round=3,
)
recent_scores: list[FraudScoreResponse] = []

api = FastAPI(title="FEDGUARD API Router")


@app.on_event("startup")
def startup() -> None:
    init_db()
    factory = get_session_factory()
    with factory() as session:
        seed_demo_data(session)


@app.get("/api/v1/health", response_model=HealthStatus)
def health() -> HealthStatus:
    with state_lock:
        return HealthStatus(
            status="healthy",
            version=__version__,
            active_round=current_round,
            connected_banks=5,
            privacy_budget_epsilon=0.0,
            uptime_seconds=time.monotonic() - started_at,
        )


@app.get("/api/v1/overview", response_model=CommandOverviewData)
def overview() -> CommandOverviewData:
    return CommandOverviewData(
        global_auc_pr=0.0,
        fraud_catch_rate=0.0,
        false_positive_rate=0.0,
        active_banks=5,
        total_banks=5,
        current_round=current_round,
        epsilon_spent=0.0,
        epsilon_limit=8.0,
        round_metrics=[],
        recent_alerts=[],
    )


@app.get("/api/v1/network/banks", response_model=BankNetworkData)
def network() -> BankNetworkData:
    banks = [
        BankNode(
            bank_id=f"bank_{name}",
            name=name.title(),
            region="US-East",
            status="online",
            samples_count=0,
            local_auc_pr=0.0,
            epsilon_spent=0.0,
            epsilon_budget=8.0,
            delta=1e-5,
            drift_score=0.0,
            last_sync=datetime.now(UTC).isoformat(),
        )
        for name in ("alpha", "beta", "gamma", "delta", "epsilon")
    ]
    return BankNetworkData(
        banks=banks,
        dp_mechanism="P1 Gaussian-RDP",
        noise_multiplier=1.1,
        clipping_norm=1.0,
        secure_aggregation=False,
    )


@app.get("/api/v1/training/status", response_model=TrainingConsoleData)
def training_status_endpoint() -> TrainingConsoleData:
    with state_lock:
        return TrainingConsoleData(
            status=training_status,
            current_round=current_round,
            total_rounds=total_rounds,
            elapsed_seconds=max(time.monotonic() - started_at, 0.0),
            aura_params=aura_params,
            round_history=[],
            last_updated=datetime.now(UTC).isoformat(),
        )


@app.put("/api/v1/training/aura", response_model=TrainingConsoleData)
def update_aura(params: AuraParameters) -> TrainingConsoleData:
    global aura_params
    with state_lock:
        aura_params = params
    return training_status_endpoint()


@app.post("/api/v1/training/{action}", response_model=TrainingConsoleData)
def training_action(action: str) -> TrainingConsoleData:
    global training_status, current_round
    if action not in {"start", "pause", "resume", "step"}:
        raise HTTPException(status_code=404, detail="Unknown training action")
    with state_lock:
        if action == "start":
            training_status = "running"
        elif action == "pause":
            training_status = "paused"
        elif action == "resume":
            training_status = "running"
        else:
            training_status = "running"
            current_round = min(current_round + 1, total_rounds)
    return training_status_endpoint()


def _risk_tier(probability: float) -> tuple[str, str]:
    if probability >= 0.85:
        return "critical", "block"
    if probability >= 0.65:
        return "high", "step_up_auth"
    if probability >= 0.35:
        return "medium", "step_up_auth"
    return "low", "approve"


@app.post("/api/v1/scoring/evaluate", response_model=FraudScoreResponse)
def evaluate(request: FraudScoreRequest) -> FraudScoreResponse:
    if request.channel not in {"card_present", "online", "wire", "ach"}:
        raise HTTPException(status_code=422, detail="Unsupported transaction channel")
    signal = 0.15
    signal += min(request.amount / 10000.0, 0.25)
    signal += min(request.velocity_1h / 20.0, 0.25)
    signal += 0.25 if request.country_mismatch else 0.0
    signal += (1.0 - request.device_trust_score) * 0.25
    probability = max(0.0, min(1.0, signal))
    tier, decision = _risk_tier(probability)
    result = FraudScoreResponse(
        transaction_id=request.transaction_id,
        fraud_probability=probability,
        risk_tier=tier,
        decision=decision,
        model_version="not-trained",
        latency_ms=0.0,
        attributions=[
            {
                "feature": "amount",
                "contribution": min(request.amount / 10000.0, 0.25),
                "value": str(request.amount),
            }
        ],
        timestamp=datetime.now(UTC).isoformat(),
    )
    with state_lock:
        recent_scores.insert(0, result)
        del recent_scores[25:]
    return result


@app.get("/api/v1/scoring/recent", response_model=list[FraudScoreResponse])
def recent_scores_endpoint() -> list[FraudScoreResponse]:
    with state_lock:
        return list(recent_scores)


@app.get("/api/v1/governance")
def governance() -> dict[str, list[dict[str, object]]]:
    return {"security_incidents": [], "models": [], "audit_logs": []}


@app.get("/api/v1/experiments")
def experiments() -> dict[str, list[dict[str, object]]]:
    return {"runs": [], "reports": []}
