"""
Synthetic transaction dataset generator.
Produces realistic fraud/legitimate transaction data with controlled patterns
that XGBoost + SHAP can clearly learn and explain.
"""

import numpy as np
import pandas as pd
from faker import Faker
from datetime import datetime, timedelta
import random
import os

fake = Faker()
np.random.seed(42)
random.seed(42)

MERCHANT_CATEGORIES = {
    "grocery": 0.05,
    "restaurant": 0.08,
    "gas_station": 0.10,
    "pharmacy": 0.06,
    "electronics": 0.25,
    "jewelry": 0.40,
    "online_transfer": 0.35,
    "atm_withdrawal": 0.30,
    "travel": 0.20,
    "entertainment": 0.12,
}

CITIES = [
    "Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai",
    "Kolkata", "Pune", "Ahmedabad", "New York", "London",
    "Dubai", "Singapore", "Tokyo", "Sydney", "Paris"
]


def generate_user_profiles(n_users=200):
    users = {}
    for _ in range(n_users):
        uid = fake.uuid4()[:8]
        home_city = random.choice(CITIES[:8])
        users[uid] = {
            "home_city": home_city,
            "mean_amount": round(random.uniform(500, 8000), 2),
            "std_amount": round(random.uniform(200, 2000), 2),
            "active_hours": (random.randint(7, 10), random.randint(20, 23)),
            "known_devices": [fake.uuid4()[:12] for _ in range(random.randint(1, 3))],
            "typical_merchants": random.sample(list(MERCHANT_CATEGORIES.keys()), k=4),
            "known_merchants_history": set(),  # For new_payee
            "transaction_history": [],  # For velocity_spike: (timestamp, amount)
            "transaction_count_24h": 0, # for tx_frequency_24h
            "last_transaction_time": None
        }
    return users


def is_odd_hour(hour, active_start, active_end):
    return not (active_start <= hour <= active_end)


def generate_transaction(user_id, profile, ts, is_fraud=False, last_ts=None):
    base_amount = profile["mean_amount"]
    std = profile["std_amount"]
    home_city = profile["home_city"]
    active_start, active_end = profile["active_hours"]
    known_devices = profile["known_devices"]
    
    hour = ts.hour

    new_payee = False
    velocity_spike = False
    tx_frequency_24h = 0

    # Calculate tx_frequency_24h based on actual history
    if last_ts and (ts - last_ts).total_seconds() < 24 * 3600:
        profile["transaction_count_24h"] += 1
    else:
        profile["transaction_count_24h"] = 1 # Reset if outside 24h window
    tx_frequency_24h = profile["transaction_count_24h"]

    if is_fraud:
        # Inject fraud signals probabilistically
        amount = round(base_amount * random.uniform(2.0, 6.0), 2)  # Slightly reduced multiplier range
        location = random.choice([c for c in CITIES if c != home_city]) if random.random() < 0.8 else home_city # 80% geo mismatch
        device_id = fake.uuid4()[:12] if random.random() < 0.9 else random.choice(known_devices) # 90% unknown device
        merchant = random.choice(random.sample(list(MERCHANT_CATEGORIES.keys()), k=2) + ["jewelry", "online_transfer", "atm_withdrawal"]) # More diverse high-risk
        hour = random.choice(list(range(0, 6)) + list(range(22, 24))) if random.random() < 0.7 else ts.hour # 70% odd hour
        ts = ts.replace(hour=hour)
        geo_mismatch = 1 if location != home_city else 0
        device_mismatch = 1 if device_id not in known_devices else 0
        hour_anomaly = 1 if is_odd_hour(hour, active_start, active_end) else 0

        if random.random() < 0.6: # 60% chance of new payee for fraud
            new_payee = True
        if random.random() < 0.7: # 70% chance of velocity spike for fraud
            velocity_spike = True

    else:
        # Legitimate transaction - introduce some slight ambiguity
        amount = round(max(50, np.random.normal(base_amount, std * 0.4)), 2)
        location = home_city if random.random() > 0.05 else random.choice(CITIES[:8]) # 5% geo mismatch
        device_id = random.choice(known_devices) if random.random() > 0.05 else fake.uuid4()[:12] # 5% unknown device for legit
        merchant = random.choice(profile["typical_merchants"])
        geo_mismatch = 0 if location == home_city else 1
        device_mismatch = 0 if device_id in known_devices else 1
        hour_anomaly = 1 if is_odd_hour(hour, active_start, active_end) and random.random() < 0.1 else 0 # 10% odd hour for legit

    # Calculate new_payee
    if merchant not in profile["known_merchants_history"]:
        new_payee = True
        profile["known_merchants_history"].add(merchant)

    # Calculate velocity_spike
    # Keep only transactions within the last 1 hour
    one_hour_ago = ts - timedelta(hours=1)
    profile["transaction_history"] = [t for t in profile["transaction_history"] if t[0] > one_hour_ago]

    if profile["transaction_history"]:
        recent_amounts = [t[1] for t in profile["transaction_history"]]
        avg_recent_amount = np.mean(recent_amounts)
        if amount > avg_recent_amount * 3 and len(recent_amounts) > 1: # Require at least 2 txns for a spike
            velocity_spike = True
    profile["transaction_history"].append((ts, amount))


    # Ensure amount deviation is calculated after potential changes to amount
    amount_deviation = (amount - base_amount) / (std + 1e-9)
    merchant_risk = MERCHANT_CATEGORIES.get(merchant, 0.15)

    return {
        "transaction_id": fake.uuid4(),
        "user_id": user_id,
        "amount": amount,
        "timestamp": ts.isoformat(),
        "location": location,
        "device_id": device_id,
        "merchant_category": merchant,
        "channel": random.choice(["mobile", "web", "POS", "ATM"]),
        "ip_address": fake.ipv4(),
        # Features for model
        "amount_deviation": round(amount_deviation, 4),
        "geo_mismatch": geo_mismatch,
        "device_mismatch": device_mismatch,
        "hour_anomaly": hour_anomaly,
        "merchant_risk_score": merchant_risk,
        "tx_frequency_24h": tx_frequency_24h,
        "new_payee": int(new_payee),
        "velocity_spike": int(velocity_spike),
        "home_city": profile["home_city"],
        "user_mean_amount": base_amount,
        # Label
        "is_fraud": int(is_fraud),
    }


def generate_dataset(n_transactions=2000, fraud_rate=0.20):
    users = generate_user_profiles(200)
    user_ids = list(users.keys())

    records = []
    # Generate transactions for each user over time
    for uid in user_ids:
        profile = users[uid]
        num_user_txns = random.randint(5, 50) # Each user has 5-50 transactions
        
        last_ts = None
        for _ in range(num_user_txns):
            # Simulate transactions happening over time, not just now
            ts = fake.date_time_between(
                start_date=datetime.now() - timedelta(days=90),
                end_date=datetime.now()
            )
            # Decide if this specific transaction is fraud
            is_fraud_txn = random.random() < fraud_rate * 0.7 # Fraud slightly less probable at transaction level

            record = generate_transaction(uid, profile, ts, is_fraud=is_fraud_txn, last_ts=last_ts)
            records.append(record)
            last_ts = ts
    
    df = pd.DataFrame(records)
    # Ensure fraud_rate is approximately maintained, as user-level generation might skew it
    actual_fraud_count = df['is_fraud'].sum()
    if actual_fraud_count < int(n_transactions * fraud_rate):
        # If not enough fraud, randomly flip some legit to fraud
        num_to_flip = int(n_transactions * fraud_rate) - actual_fraud_count
        legit_indices = df[df['is_fraud'] == 0].sample(n=min(num_to_flip, len(df[df['is_fraud'] == 0])), random_state=42).index
        df.loc[legit_indices, 'is_fraud'] = 1
        df.loc[legit_indices, 'velocity_spike'] = 1 # Assume these flipped are also spikes
        df.loc[legit_indices, 'new_payee'] = 1 # Assume these flipped are new payees

    df = df.sample(n=min(n_transactions, len(df)), random_state=42).reset_index(drop=True)

    return df


if __name__ == "__main__":
    os.makedirs("../data", exist_ok=True)
    print("Generating synthetic transaction dataset...")
    df = generate_dataset(n_transactions=2000, fraud_rate=0.20)
    out_path = "../data/synthetic_transactions.csv"
    df.to_csv(out_path, index=False)
    print(f"Dataset saved: {out_path}")
    print(f"Total: {len(df)} | Fraud: {df['is_fraud'].sum()} | Legit: {(df['is_fraud']==0).sum()}")
    print(df[["amount", "amount_deviation", "geo_mismatch", "device_mismatch", "hour_anomaly", "tx_frequency_24h", "new_payee", "velocity_spike", "is_fraud"]].describe())


if __name__ == "__main__":
    os.makedirs("../data", exist_ok=True)
    print("Generating synthetic transaction dataset...")
    df = generate_dataset(n_transactions=2000, fraud_rate=0.20)
    out_path = "../data/synthetic_transactions.csv"
    df.to_csv(out_path, index=False)
    print(f"Dataset saved: {out_path}")
    print(f"Total: {len(df)} | Fraud: {df['is_fraud'].sum()} | Legit: {(df['is_fraud']==0).sum()}")
    print(df[["amount", "amount_deviation", "geo_mismatch", "device_mismatch", "hour_anomaly", "tx_frequency_24h", "new_payee", "velocity_spike", "is_fraud"]].describe())
