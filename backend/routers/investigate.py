from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from models.database import get_db, Transaction
from schemas.schemas import TransactionIngest, InvestigateResponse, PredictResponse, ExplainResponse
from agents.detector import DetectorAgent
from agents.explainer import ExplainerAgent
from agents.investigator import InvestigatorAgent

router = APIRouter(tags=["Investigation"])
detector = DetectorAgent()
explainer = ExplainerAgent()
investigator = InvestigatorAgent()


@router.post("/ingest", summary="Ingest transaction and run full A2A pipeline")
async def ingest_and_investigate(
    body: TransactionIngest,
    db: AsyncSession = Depends(get_db),
):
    tx_dict = body.model_dump()

    # Idempotency check
    existing = await db.execute(
        select(Transaction).where(Transaction.transaction_id == body.transaction_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Transaction already processed")

    # Agent 1: Detect
    detect_result = await detector.run(tx_dict)

    # Agent 2: Explain
    explain_result = await explainer.run(tx_dict, detect_result)

    # Agent 3: Investigate
    investigate_result = await investigator.run(tx_dict, db)

    # Persist to DB
    tx_record = Transaction(
        transaction_id=body.transaction_id,
        user_id=body.user_id,
        amount=body.amount,
        currency=body.currency,
        timestamp=body.timestamp,
        location=body.location,
        device_id=body.device_id,
        merchant_category=body.merchant_category,
        channel=body.channel,
        ip_address=body.ip_address,
        amount_deviation=body.amount_deviation,
        tx_frequency_24h=body.tx_frequency_24h,
        geo_mismatch=body.geo_mismatch,
        device_mismatch=body.device_mismatch,
        hour_anomaly=body.hour_anomaly,
        merchant_risk_score=body.merchant_risk_score,
        risk_score=detect_result["risk_score"],
        confidence=detect_result["confidence"],
        flagged=detect_result["flagged"],
        top_features=detect_result.get("top_features"),
        stabilizing_features=detect_result.get("stabilizing_features"),
        explanation_text=explain_result.get("explanation"),
        key_factors=explain_result.get("key_factors"),
        risk_summary=explain_result.get("risk_summary"),
        risk_severity=explain_result.get("risk_severity"),
        counterfactual=explain_result.get("counterfactual"),
        recommended_actions=explain_result.get("recommended_actions"),
        status="pending",
    )
    db.add(tx_record)
    await db.commit()

    return {
        "transaction_id": body.transaction_id,
        "predict": {
            "risk_score": detect_result["risk_score"],
            "confidence": detect_result["confidence"],
            "flagged": detect_result["flagged"],
            "top_features": detect_result.get("top_features", []),
            "stabilizing_features": detect_result.get("stabilizing_features", []),
        },
        "explain": {
            "explanation_text": explain_result.get("explanation"),
            "key_factors": explain_result.get("key_factors", []),
            "risk_summary": explain_result.get("risk_summary"),
            "risk_severity": explain_result.get("risk_severity"),
            "counterfactual": explain_result.get("counterfactual"),
            "recommended_actions": explain_result.get("recommended_actions", []),
            "llm_provider": explain_result.get("llm_provider"),
        },
        "user_history_summary": investigate_result.get("user_history_summary"),
        "similar_flagged_count": investigate_result.get("similar_flagged_count", 0),
    }


@router.post("/predict", summary="Run fraud detection only (no explanation)")
async def predict_only(body: TransactionIngest):
    tx_dict = body.model_dump()
    result = await detector.run(tx_dict)
    return {
        "transaction_id": body.transaction_id,
        "risk_score": result["risk_score"],
        "confidence": result["confidence"],
        "flagged": result["flagged"],
        "top_features": result.get("top_features", []),
        "stabilizing_features": result.get("stabilizing_features", []),
    }
