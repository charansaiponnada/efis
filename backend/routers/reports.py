from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.database import get_db, Transaction, AuditLog
from agents.reporter import ReporterAgent

router = APIRouter(prefix="/report", tags=["Reports"])
reporter = ReporterAgent()


def tx_to_dict(tx: Transaction) -> dict:
    return {
        "transaction_id": tx.transaction_id,
        "user_id": tx.user_id,
        "amount": tx.amount,
        "currency": tx.currency,
        "timestamp": str(tx.timestamp),
        "location": tx.location,
        "device_id": tx.device_id,
        "merchant_category": tx.merchant_category,
        "channel": tx.channel,
        "amount_deviation": tx.amount_deviation,
        "geo_mismatch": tx.geo_mismatch,
        "device_mismatch": tx.device_mismatch,
        "hour_anomaly": tx.hour_anomaly,
        "merchant_risk_score": tx.merchant_risk_score,
    }


@router.get("/{transaction_id}", summary="Get structured JSON report")
async def get_report(transaction_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Transaction).where(Transaction.transaction_id == transaction_id))
    tx = result.scalar_one_or_none()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")

    report_result = await reporter.run(
        transaction=tx_to_dict(tx),
        detect_result={
            "risk_score": tx.risk_score,
            "confidence": tx.confidence,
            "flagged": tx.flagged,
            "top_features": tx.top_features or [],
            "stabilizing_features": tx.stabilizing_features or [],
        },
        explain_result={
            "explanation": tx.explanation_text,
            "key_factors": tx.key_factors or [],
            "risk_summary": tx.risk_summary,
            "risk_severity": tx.risk_severity,
            "counterfactual": tx.counterfactual,
            "recommended_actions": tx.recommended_actions or [],
            "llm_provider": "stored",
        },
        investigate_result={
            "user_history_summary": "See transaction history.",
            "similar_flagged_count": 0,
        },
    )

    report = report_result["report"]
    report.pop("pdf_bytes", None)
    return report


@router.post("/{transaction_id}/export", summary="Export PDF report")
async def export_pdf(transaction_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Transaction).where(Transaction.transaction_id == transaction_id))
    tx = result.scalar_one_or_none()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")

    report_result = await reporter.run(
        transaction=tx_to_dict(tx),
        detect_result={
            "risk_score": tx.risk_score,
            "confidence": tx.confidence,
            "flagged": tx.flagged,
            "top_features": tx.top_features or [],
            "stabilizing_features": tx.stabilizing_features or [],
        },
        explain_result={
            "explanation": tx.explanation_text,
            "key_factors": tx.key_factors or [],
            "risk_summary": tx.risk_summary,
            "risk_severity": tx.risk_severity,
            "counterfactual": tx.counterfactual,
            "recommended_actions": tx.recommended_actions or [],
            "llm_provider": "stored",
        },
        investigate_result={
            "user_history_summary": "See transaction history.",
            "similar_flagged_count": 0,
        },
    )

    pdf_bytes = report_result["report"].get("pdf_bytes")
    if not pdf_bytes:
        raise HTTPException(status_code=500, detail="PDF generation failed")

    # Log report generation
    log = AuditLog(
        transaction_id=transaction_id,
        action="report_generated",
        extra_data={"format": "pdf"},
    )
    db.add(log)
    await db.commit()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=EFIS-{transaction_id[:8]}.pdf"},
    )
