"""
DetectorAgent — Agent 1 of the A2A pipeline.
Runs XGBoost fraud model + SHAP feature attribution.
"""

from ml.predict import predict_from_transaction


class DetectorAgent:
    name = "DetectorAgent"

    async def run(self, transaction: dict) -> dict:
        result = predict_from_transaction(transaction)
        return {
            "agent": self.name,
            "transaction_id": transaction.get("transaction_id"),
            **result,
        }
