from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from datetime import datetime, date
from typing import Optional

from models.database import get_db, Transaction, AuditLog
from schemas.schemas import (
    TransactionListResponse, TransactionListItem,
    TransactionDetail, AnalystActionRequest, AnalystActionResponse,
    DashboardStats,
)

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get("", response_model=TransactionListResponse)
async def list_transactions(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    flagged: Optional[bool] = None,
    risk_min: Optional[float] = None,
    risk_max: Optional[float] = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(Transaction)

    if status:
        query = query.where(Transaction.status == status)
    if flagged is not None:
        query = query.where(Transaction.flagged == flagged)
    if risk_min is not None:
        query = query.where(Transaction.risk_score >= risk_min)
    if risk_max is not None:
        query = query.where(Transaction.risk_score <= risk_max)

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar()

    query = query.order_by(desc(Transaction.risk_score)).offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    transactions = result.scalars().all()

    return TransactionListResponse(
        items=[TransactionListItem.model_validate(t) for t in transactions],
        total=total,
        page=page,
        limit=limit,
    )


@router.get("/stats", response_model=DashboardStats)
async def get_stats(db: AsyncSession = Depends(get_db)):
    today = date.today()

    flagged_today = await db.execute(
        select(func.count()).where(Transaction.flagged == True)
        .where(func.date(Transaction.created_at) == today)
    )
    avg_score = await db.execute(select(func.avg(Transaction.risk_score)).where(Transaction.flagged == True))
    pending = await db.execute(select(func.count()).where(Transaction.status == "pending"))
    total = await db.execute(select(func.count()))
    fp = await db.execute(select(func.count()).where(Transaction.status == "false_positive"))
    reviewed = await db.execute(select(func.count()).where(Transaction.status != "pending"))

    total_v = total.scalar() or 1
    reviewed_v = reviewed.scalar() or 1
    fp_v = fp.scalar() or 0
    fp_rate = round((fp_v / reviewed_v) * 100, 1) if reviewed_v > 0 else 0.0

    return DashboardStats(
        total_flagged_today=flagged_today.scalar() or 0,
        avg_risk_score=round(avg_score.scalar() or 0.0, 4),
        false_positive_rate=fp_rate,
        avg_investigation_time_sec=87.5,
        total_transactions=total_v,
        pending_review=pending.scalar() or 0,
    )


@router.get("/{transaction_id}", response_model=TransactionDetail)
async def get_transaction(transaction_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Transaction).where(Transaction.transaction_id == transaction_id))
    tx = result.scalar_one_or_none()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return TransactionDetail.model_validate(tx)


@router.patch("/{transaction_id}/action", response_model=AnalystActionResponse)
async def analyst_action(
    transaction_id: str,
    body: AnalystActionRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Transaction).where(Transaction.transaction_id == transaction_id))
    tx = result.scalar_one_or_none()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")

    action_to_status = {
        "approve": "reviewed",
        "escalate": "escalated",
        "false_positive": "false_positive",
        "note": tx.status,
    }

    tx.status = action_to_status.get(body.action, tx.status)
    tx.analyst_id = body.analyst_id
    tx.analyst_note = body.note
    tx.reviewed_at = datetime.utcnow()

    log = AuditLog(
        transaction_id=transaction_id,
        analyst_id=body.analyst_id,
        action=body.action,
        note=body.note,
        timestamp=datetime.utcnow(),
    )
    db.add(log)
    await db.commit()

    return AnalystActionResponse(
        transaction_id=transaction_id,
        action=body.action,
        status=tx.status,
        timestamp=datetime.utcnow(),
    )
