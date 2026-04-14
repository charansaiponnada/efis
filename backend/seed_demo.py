"""
Demo seed script — pre-loads 3 compelling scenarios for hackathon demo.

Scenario A: Clear fraud (geo anomaly + unknown device + amount spike)
Scenario B: False positive (high score but strong stabilizing signals)
Scenario C: Medium risk (ambiguous — borderline case)

Run: python seed_demo.py
"""

import httpx
import asyncio
from datetime import datetime, timedelta
import random

API = "http://localhost:8000"

DEMO_TRANSACTIONS = [
    # ─── Scenario A: Clear Fraud ─────────────────────────────────
    {
        "transaction_id": "demo-fraud-001-clear",
        "user_id": "user-priya-sharma",
        "amount": 87500.00,
        "currency": "INR",
        "timestamp": (datetime.utcnow() - timedelta(minutes=15)).isoformat(),
        "location": "Singapore",
        "device_id": "unknown-device-xyz-9912",
        "merchant_category": "jewelry",
        "channel": "web",
        "ip_address": "185.220.101.45",
        "amount_deviation": 4.8,
        "tx_frequency_24h": 9,
        "geo_mismatch": True,
        "device_mismatch": True,
        "hour_anomaly": True,
        "merchant_risk_score": 0.40,
    },

    # ─── Scenario B: False Positive ───────────────────────────────
    {
        "transaction_id": "demo-fp-002-legit",
        "user_id": "user-rahul-verma",
        "amount": 45000.00,
        "currency": "INR",
        "timestamp": (datetime.utcnow() - timedelta(hours=2)).isoformat(),
        "location": "Dubai",
        "device_id": "rahul-iphone-known-001",
        "merchant_category": "travel",
        "channel": "mobile",
        "ip_address": "31.13.72.36",
        "amount_deviation": 2.9,
        "tx_frequency_24h": 2,
        "geo_mismatch": True,
        "device_mismatch": False,     # Known device — stabilizing
        "hour_anomaly": False,         # Normal hour — stabilizing
        "merchant_risk_score": 0.20,  # Travel — lower risk
    },

    # ─── Scenario C: Medium Risk — Borderline ─────────────────────
    {
        "transaction_id": "demo-medium-003-borderline",
        "user_id": "user-ananya-iyer",
        "amount": 12800.00,
        "currency": "INR",
        "timestamp": (datetime.utcnow() - timedelta(hours=5)).isoformat(),
        "location": "Mumbai",
        "device_id": "ananya-samsung-002",
        "merchant_category": "electronics",
        "channel": "web",
        "ip_address": "103.21.244.0",
        "amount_deviation": 1.8,
        "tx_frequency_24h": 3,
        "geo_mismatch": False,
        "device_mismatch": False,
        "hour_anomaly": True,          # Late night — slight anomaly
        "merchant_risk_score": 0.25,
    },

    # ─── Scenario D: Critical Fraud — Velocity Attack ─────────────
    {
        "transaction_id": "demo-critical-004-velocity",
        "user_id": "user-amit-patel",
        "amount": 150000.00,
        "currency": "INR",
        "timestamp": (datetime.utcnow() - timedelta(minutes=3)).isoformat(),
        "location": "New York",
        "device_id": "unknown-device-burner-2291",
        "merchant_category": "online_transfer",
        "channel": "web",
        "ip_address": "45.33.32.156",
        "amount_deviation": 6.2,
        "tx_frequency_24h": 14,
        "geo_mismatch": True,
        "device_mismatch": True,
        "hour_anomaly": True,
        "merchant_risk_score": 0.35,
    },

    # ─── Scenario E: Low Risk — Routine Transaction ───────────────
    {
        "transaction_id": "demo-safe-005-routine",
        "user_id": "user-deepa-nair",
        "amount": 2200.00,
        "currency": "INR",
        "timestamp": (datetime.utcnow() - timedelta(hours=1)).isoformat(),
        "location": "Bangalore",
        "device_id": "deepa-macbook-001",
        "merchant_category": "grocery",
        "channel": "mobile",
        "ip_address": "49.36.0.0",
        "amount_deviation": 0.3,
        "tx_frequency_24h": 1,
        "geo_mismatch": False,
        "device_mismatch": False,
        "hour_anomaly": False,
        "merchant_risk_score": 0.05,
    },
]


async def seed():
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Health check
        try:
            r = await client.get(f"{API}/health")
            r.raise_for_status()
            print("✓ Backend is running\n")
        except Exception:
            print("✗ Backend not reachable — make sure docker-compose is up")
            return

        print("Seeding demo transactions...\n")
        labels = [
            "🚨 Scenario A: Clear Fraud (geo + device + amount spike)",
            "✅ Scenario B: False Positive (legit travel transaction)",
            "⚠️  Scenario C: Medium Risk (borderline — electronics at night)",
            "🔴 Scenario D: Critical — Velocity Attack",
            "🟢 Scenario E: Safe — Routine Grocery",
        ]

        for tx, label in zip(DEMO_TRANSACTIONS, labels):
            print(f"  {label}")
            try:
                r = await client.post(f"{API}/ingest", json=tx)
                if r.status_code == 409:
                    print(f"     → Already exists (skipped)\n")
                    continue
                r.raise_for_status()
                data = r.json()
                score = data["predict"]["risk_score"]
                severity = data["explain"]["risk_severity"]
                provider = data["explain"]["llm_provider"]
                print(f"     → Risk: {score:.2%} | Severity: {severity} | LLM: {provider}\n")
            except Exception as e:
                print(f"     → Failed: {e}\n")

    print("\n✓ Demo data seeded. Open http://localhost:3000 to see the dashboard.")
    print("\nDemo IDs for direct navigation:")
    for tx in DEMO_TRANSACTIONS:
        print(f"  /transaction/{tx['transaction_id']}")


if __name__ == "__main__":
    asyncio.run(seed())
