from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class RiskSeverity(str, Enum):
    critical = "Critical"
    high = "High"
    medium = "Medium"
    low = "Low"


class TransactionStatus(str, Enum):
    pending = "pending"
    reviewed = "reviewed"
    escalated = "escalated"
    false_positive = "false_positive"


class AnalystAction(str, Enum):
    approve = "approve"
    escalate = "escalate"
    false_positive = "false_positive"
    note = "note"


# ── Ingest ──────────────────────────────────────────────────────

class TransactionIngest(BaseModel):
    transaction_id: str = Field(..., min_length=1)
    user_id: str = Field(..., min_length=1)
    amount: float = Field(..., gt=0)
    currency: str = Field(default="INR")
    timestamp: datetime
    location: str = Field(..., min_length=1)
    device_id: str = Field(..., min_length=1)
    merchant_category: str = Field(..., min_length=1)
    channel: str = Field(default="web")
    ip_address: Optional[str] = None

    # Pre-computed features (optional — backend can compute if missing)
    amount_deviation: Optional[float] = 0.0
    tx_frequency_24h: Optional[int] = 1
    geo_mismatch: Optional[bool] = False
    device_mismatch: Optional[bool] = False
    hour_anomaly: Optional[bool] = False
    merchant_risk_score: Optional[float] = 0.1

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Amount must be positive")
        return round(v, 2)


# ── Feature Contribution ─────────────────────────────────────────

class FeatureContribution(BaseModel):
    name: str
    label: str
    shap_value: float
    raw_value: float
    direction: str  # fraud | legitimate


# ── Predict Response ─────────────────────────────────────────────

class PredictResponse(BaseModel):
    transaction_id: str
    risk_score: float
    confidence: float
    flagged: bool
    top_features: List[FeatureContribution]
    stabilizing_features: List[FeatureContribution]


# ── Explanation ──────────────────────────────────────────────────

class KeyFactor(BaseModel):
    factor: str
    reasoning: str


class ExplainResponse(BaseModel):
    transaction_id: str
    explanation_text: str
    key_factors: List[KeyFactor]
    risk_summary: str
    risk_severity: RiskSeverity
    counterfactual: str
    recommended_actions: List[str]
    llm_provider: str  # gemini | ollama | rule_based


# ── Full Investigation Response ──────────────────────────────────

class InvestigateResponse(BaseModel):
    transaction_id: str
    predict: PredictResponse
    explain: ExplainResponse
    user_history_summary: Optional[str] = None
    similar_flagged_count: Optional[int] = 0


# ── Transaction Detail ────────────────────────────────────────────

class TransactionDetail(BaseModel):
    transaction_id: str
    user_id: str
    amount: float
    currency: str
    timestamp: datetime
    location: str
    device_id: str
    merchant_category: str
    channel: str
    risk_score: Optional[float]
    confidence: Optional[float]
    flagged: Optional[bool]
    risk_severity: Optional[str]
    status: str
    explanation_text: Optional[str]
    key_factors: Optional[list]
    counterfactual: Optional[str]
    recommended_actions: Optional[list]
    top_features: Optional[list]
    stabilizing_features: Optional[list]
    analyst_note: Optional[str]
    reviewed_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Transaction List ──────────────────────────────────────────────

class TransactionListItem(BaseModel):
    transaction_id: str
    user_id: str
    amount: float
    currency: str
    timestamp: datetime
    merchant_category: str
    location: str
    risk_score: Optional[float]
    risk_severity: Optional[str]
    flagged: Optional[bool]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class TransactionListResponse(BaseModel):
    items: List[TransactionListItem]
    total: int
    page: int
    limit: int


# ── Analyst Action ────────────────────────────────────────────────

class AnalystActionRequest(BaseModel):
    action: AnalystAction
    analyst_id: str = Field(default="analyst_001")
    note: Optional[str] = None


class AnalystActionResponse(BaseModel):
    transaction_id: str
    action: str
    status: str
    timestamp: datetime


# ── Stats ─────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_flagged_today: int
    avg_risk_score: float
    false_positive_rate: float
    avg_investigation_time_sec: float
    total_transactions: int
    pending_review: int
