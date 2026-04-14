from sqlalchemy import Column, String, Float, Boolean, DateTime, JSON, Text, Integer
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from datetime import datetime
import os


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://efis:efispassword@localhost:5432/efisdb"
)

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Transaction(Base):
    __tablename__ = "transactions"

    transaction_id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String, default="INR")
    timestamp = Column(DateTime, nullable=False)
    location = Column(String, nullable=False)
    device_id = Column(String, nullable=False)
    merchant_category = Column(String, nullable=False)
    channel = Column(String, default="web")
    ip_address = Column(String, nullable=True)

    # Derived features (stored for audit)
    amount_deviation = Column(Float, default=0.0)
    tx_frequency_24h = Column(Integer, default=1)
    geo_mismatch = Column(Boolean, default=False)
    device_mismatch = Column(Boolean, default=False)
    hour_anomaly = Column(Boolean, default=False)
    merchant_risk_score = Column(Float, default=0.1)

    # Model output
    risk_score = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    flagged = Column(Boolean, default=False)
    top_features = Column(JSON, nullable=True)
    stabilizing_features = Column(JSON, nullable=True)

    # Explanation
    explanation_text = Column(Text, nullable=True)
    key_factors = Column(JSON, nullable=True)
    risk_summary = Column(Text, nullable=True)
    risk_severity = Column(String, nullable=True)
    counterfactual = Column(Text, nullable=True)
    recommended_actions = Column(JSON, nullable=True)

    # Review
    status = Column(String, default="pending")  # pending | reviewed | escalated | false_positive
    analyst_id = Column(String, nullable=True)
    analyst_note = Column(Text, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(String, index=True, nullable=False)
    analyst_id = Column(String, nullable=True)
    action = Column(String, nullable=False)  # approve | escalate | false_positive | note | report_generated
    note = Column(Text, nullable=True)
    extra_data = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
