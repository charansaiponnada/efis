"""
InvestigatorAgent — Agent 3 of the A2A pipeline.
Queries user transaction history to surface behavioral patterns.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from models.database import Transaction
from datetime import datetime, timedelta


class InvestigatorAgent:
    name = "InvestigatorAgent"

    async def run(self, transaction: dict, db: AsyncSession) -> dict:
        user_id = transaction.get("user_id")
        tx_id = transaction.get("transaction_id")

        try:
            # Recent transactions for this user (last 30 days)
            cutoff = datetime.utcnow() - timedelta(days=30)
            result = await db.execute(
                select(Transaction)
                .where(Transaction.user_id == user_id)
                .where(Transaction.transaction_id != tx_id)
                .where(Transaction.created_at >= cutoff)
                .order_by(Transaction.created_at.desc())
                .limit(20)
            )
            recent_txs = result.scalars().all()

            if not recent_txs:
                return {
                    "agent": self.name,
                    "user_history_summary": "Insufficient transaction history for this user. Treat with caution.",
                    "similar_flagged_count": 0,
                }

            total = len(recent_txs)
            flagged_count = sum(1 for t in recent_txs if t.flagged)
            avg_amount = sum(t.amount for t in recent_txs) / total
            locations = list({t.location for t in recent_txs})
            false_positives = sum(1 for t in recent_txs if t.status == "false_positive")

            # Similar flagged (same merchant category)
            same_merchant_flagged = sum(
                1 for t in recent_txs
                if t.merchant_category == transaction.get("merchant_category") and t.flagged
            )

            summary_parts = [
                f"User has {total} transactions in the last 30 days.",
                f"Average transaction amount: {avg_amount:.0f} {transaction.get('currency', 'INR')}.",
                f"Known locations: {', '.join(locations[:4])}.",
            ]

            if flagged_count > 0:
                summary_parts.append(f"{flagged_count} previously flagged transactions ({false_positives} were false positives).")
            else:
                summary_parts.append("No previously flagged transactions — first anomaly detected.")

            if same_merchant_flagged:
                summary_parts.append(f"{same_merchant_flagged} prior flags in same merchant category ({transaction.get('merchant_category')}).")

            return {
                "agent": self.name,
                "user_history_summary": " ".join(summary_parts),
                "similar_flagged_count": same_merchant_flagged,
                "total_recent_txs": total,
                "flagged_in_period": flagged_count,
            }

        except Exception as e:
            print(f"[InvestigatorAgent] Error: {e}")
            return {
                "agent": self.name,
                "user_history_summary": "Could not retrieve user history.",
                "similar_flagged_count": 0,
            }
