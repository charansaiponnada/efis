# 🛡️ EFIS — Explainable Fraud Intelligence System

> *"Fraud detected" is not an explanation. EFIS is.*

An AI-powered decision-support platform that transforms opaque ML fraud detection into real-time, human-readable intelligence. Built for fraud analysts, compliance officers, and the banking systems that serve them.

---

## ✨ What Makes EFIS Different

| Capability | Traditional Fraud Tool | EFIS |
|---|---|---|
| Fraud detection | ✓ | ✓ XGBoost + SHAP |
| Why it was flagged | ✗ | ✓ Natural language explanation |
| Feature-level reasoning | Basic | ✓ SHAP values + directional analysis |
| Counterfactual insight | ✗ | ✓ "What would flip this decision" |
| Multi-agent investigation | ✗ | ✓ 4-agent A2A pipeline |
| False positive intelligence | ✗ | ✓ Stabilizing signals surfaced |
| Compliance report | Manual | ✓ One-click PDF export |
| Legacy system integration | Hard | ✓ REST + OpenAPI (Swagger) |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Next.js 14 Frontend                       │
│         Dashboard · Investigation · Reports                  │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST API
┌──────────────────────────▼──────────────────────────────────┐
│                   FastAPI Backend                            │
│                                                              │
│  POST /ingest ──► A2A Agent Pipeline:                        │
│                                                              │
│  ┌─────────────┐   ┌─────────────┐   ┌──────────────────┐  │
│  │  Detector   │──►│  Explainer  │──►│   Investigator   │  │
│  │  XGBoost    │   │ Gemini Flash│   │  History Query   │  │
│  │  + SHAP     │   │ →Ollama     │   │  Pattern Detect  │  │
│  │             │   │ →Rule-based │   │                  │  │
│  └─────────────┘   └─────────────┘   └──────────────────┘  │
│                                              │               │
│                                    ┌─────────▼──────────┐   │
│                                    │     Reporter        │   │
│                                    │  JSON + PDF report  │   │
│                                    └────────────────────┘   │
└──────────────────────────┬──────────────────────────────────┘
                           │
         ┌─────────────────┼──────────────┐
         ▼                 ▼              ▼
   PostgreSQL           Gemini        Ollama
   (Neon free)      2.5 Flash API   llama3.1
                     (primary)      (fallback)
```

---

## 🚀 Quick Start — Local (Docker)

### Prerequisites
- Docker + Docker Compose
- Gemini API key (free): https://aistudio.google.com/apikey

### 1. Clone & Configure

```bash
git clone https://github.com/your-org/efis.git
cd efis
cp .env.example .env
```

Edit `.env` and add your Gemini API key:
```
GEMINI_API_KEY=your_key_here
```

### 2. Start All Services

```bash
docker-compose up --build
```

This starts:
- Frontend → http://localhost:3000
- Backend API → http://localhost:8000
- API Docs (Swagger) → http://localhost:8000/docs
- PostgreSQL → localhost:5432
- Ollama → localhost:11434 (auto-pulls llama3.1 on first use)

### 3. Train Model + Seed Demo Data

```bash
# Train the XGBoost fraud model
docker exec efis_backend python ml/train.py

# Seed 5 demo scenarios for the hackathon presentation
docker exec efis_backend python seed_demo.py
```

### 4. Pull Ollama Model (optional — for LLM fallback)

```bash
docker exec efis_ollama ollama pull llama3.1
```

### 5. Open the App

```
http://localhost:3000
```

---

## ☁️ Zero-Cost Cloud Deployment

### Backend → Koyeb (free, always-on, no cold starts)

1. Push to GitHub
2. Go to https://app.koyeb.com → **Create Service** → **Docker**
3. Point to your repo, set context to `backend/`
4. Add environment variables from `.env.example`
5. For `DATABASE_URL` use your Neon connection string
6. Deploy → get your URL: `https://efis-api-xxx.koyeb.app`

### Database → Neon (free PostgreSQL)

1. Go to https://neon.tech → Create project
2. Copy the connection string
3. Set as `DATABASE_URL` in Koyeb (use `postgresql+asyncpg://...` format)

### Frontend → Vercel (free, instant)

1. Go to https://vercel.com → Import your repo
2. Set root directory to `frontend/`
3. Set env var: `NEXT_PUBLIC_API_URL=https://your-efis-api.koyeb.app`
4. Deploy → get your URL

### LLM → Gemini 2.5 Flash (free tier)

- Free quota: 1,500 requests/day, 1M tokens/day
- Get key: https://aistudio.google.com/apikey
- No credit card required

**Total monthly cost: $0.00**

---

## 🎬 Demo Script (Hackathon Presentation)

### Opening Line
> *"Modern fraud detection is a black box. A transaction gets flagged. Nobody knows why. The analyst guesses. The customer gets declined. EFIS fixes all three problems — simultaneously."*

### Demo Flow (5 minutes)

**Step 1 — Dashboard** (30 sec)
- Show transactions sorted by risk score
- Point out: color-coded severity, pending review count, false positive rate

**Step 2 — Clear Fraud Case** (90 sec)
- Click `demo-fraud-001-clear` (₹87,500 jewelry purchase from Singapore)
- Walk through: 92% risk score → AI explanation → top 3 SHAP features → reasoning timeline
- *"In under 2 seconds, the analyst knows exactly why this was flagged"*

**Step 3 — False Positive Case** (90 sec)
- Click `demo-fp-002-legit` (₹45,000 travel booking from Dubai)
- Show counterfactual panel: *"Known device + normal hour = this is probably legitimate travel"*
- Mark as False Positive → *"EFIS just saved a customer relationship"*

**Step 4 — Compliance Report** (60 sec)
- Click Export PDF on any transaction
- Show the generated report: case number, risk rationale, audit trail
- *"One click. Compliance-ready. Zero manual work."*

**Step 5 — API / Legacy Integration** (30 sec)
- Open http://localhost:8000/docs
- Show Swagger UI with all endpoints
- *"Any legacy banking system integrates with one REST call"*

### Closing Line
> *"EFIS doesn't replace the fraud analyst. It gives them a co-pilot. Every flagged transaction comes with a complete brief — in under 2 seconds. That's what explainable AI looks like in production."*

---

## 📡 API Reference

### Ingest + Investigate (Full A2A Pipeline)
```http
POST /ingest
Content-Type: application/json

{
  "transaction_id": "txn-001",
  "user_id": "user-123",
  "amount": 87500.00,
  "currency": "INR",
  "timestamp": "2025-06-15T02:34:00",
  "location": "Singapore",
  "device_id": "unknown-device-xyz",
  "merchant_category": "jewelry",
  "channel": "web",
  "amount_deviation": 4.8,
  "tx_frequency_24h": 9,
  "geo_mismatch": true,
  "device_mismatch": true,
  "hour_anomaly": true,
  "merchant_risk_score": 0.40
}
```

**Response:**
```json
{
  "transaction_id": "txn-001",
  "predict": {
    "risk_score": 0.9231,
    "confidence": 0.9231,
    "flagged": true,
    "top_features": [...],
    "stabilizing_features": [...]
  },
  "explain": {
    "explanation_text": "This transaction...",
    "key_factors": [...],
    "risk_severity": "Critical",
    "counterfactual": "If the device were recognized...",
    "recommended_actions": [...],
    "llm_provider": "gemini"
  },
  "user_history_summary": "User has 12 transactions in last 30 days...",
  "similar_flagged_count": 0
}
```

### Other Endpoints
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/transactions` | List all transactions (filterable) |
| `GET` | `/transactions/stats` | Dashboard statistics |
| `GET` | `/transactions/{id}` | Transaction detail |
| `PATCH` | `/transactions/{id}/action` | Analyst action (approve/escalate/FP) |
| `POST` | `/predict` | Fraud score only (no explanation) |
| `GET` | `/report/{id}` | Structured JSON report |
| `POST` | `/report/{id}/export` | Download PDF report |
| `GET` | `/docs` | Interactive Swagger UI |
| `GET` | `/health` | Health check |

---

## 📁 Project Structure

```
efis/
├── docker-compose.yml          # Local: all services in one command
├── koyeb.yaml                  # Cloud: Koyeb deployment config
├── .env.example                # Environment variables template
├── .gitignore
│
├── backend/                    # FastAPI — deploy to Koyeb
│   ├── main.py                 # App entry point + CORS + lifespan
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── seed_demo.py            # Pre-seeds 5 demo scenarios
│   │
│   ├── agents/                 # A2A pipeline (4 agents)
│   │   ├── detector.py         # Agent 1: XGBoost + SHAP inference
│   │   ├── explainer.py        # Agent 2: Gemini → Ollama → rule-based
│   │   ├── investigator.py     # Agent 3: User history & pattern query
│   │   └── reporter.py         # Agent 4: JSON + PDF report assembly
│   │
│   ├── ml/
│   │   ├── data_gen.py         # Synthetic dataset (2000 txns, 20% fraud)
│   │   ├── train.py            # XGBoost training + SHAP explainer
│   │   └── predict.py          # Inference + SHAP feature attribution
│   │
│   ├── models/
│   │   └── database.py         # SQLAlchemy models (Transaction, AuditLog)
│   │
│   ├── schemas/
│   │   └── schemas.py          # Pydantic v2 request/response schemas
│   │
│   └── routers/
│       ├── investigate.py      # POST /ingest, POST /predict
│       ├── transactions.py     # GET/PATCH /transactions
│       └── reports.py          # GET/POST /report
│
├── frontend/                   # Next.js 14 — deploy to Vercel
│   ├── app/
│   │   ├── layout.tsx          # Root layout + sidebar navigation
│   │   ├── page.tsx            # Dashboard: stats + transaction table
│   │   ├── transaction/[id]/
│   │   │   └── page.tsx        # Investigation workspace
│   │   └── reports/
│   │       └── page.tsx        # Compliance reports + PDF export
│   ├── lib/
│   │   └── api.ts              # Typed API client
│   ├── vercel.json
│   └── [config files]
│
└── data/
    └── synthetic_transactions.csv
```

---

## 🧠 Tech Stack

| Layer | Technology | Why |
|---|---|---|
| Frontend | Next.js 14 + TailwindCSS | App Router, Vercel-native, fast |
| Backend | FastAPI + Python 3.11 | Async, auto-OpenAPI, fast |
| Database | PostgreSQL 16 (Neon) | Free, serverless, production-grade |
| Fraud Model | XGBoost + SHAP | Interpretable, fast, high accuracy |
| LLM Primary | Gemini 2.5 Flash | Free tier, generous limits, fast |
| LLM Fallback | Ollama (llama3.1) | Local, zero cost, no API dependency |
| Final Fallback | Rule-based SHAP | Deterministic, never fails |
| Agent Framework | Custom A2A pipeline | Lightweight, no LangChain overhead |
| Reports | ReportLab | Python-native PDF, zero cost |
| Charts | Recharts | React-native, lightweight |
| Local Infra | Docker Compose | One command to run everything |
| Cloud Backend | Koyeb free tier | Always-on, no cold starts, free |
| Cloud Frontend | Vercel free tier | Instant deploy, always-on, free |

**Total infrastructure cost: $0/month**

---

## 🔧 Environment Variables

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `GEMINI_API_KEY` | Yes | Google AI Studio API key (free) |
| `GEMINI_MODEL` | No | Default: `gemini-2.5-flash` |
| `OLLAMA_BASE_URL` | No | Default: `http://ollama:11434` |
| `OLLAMA_MODEL` | No | Default: `llama3.1` |
| `FRAUD_THRESHOLD` | No | Default: `0.70` |
| `ALLOWED_ORIGINS` | Yes (prod) | Comma-separated CORS origins |
| `SECRET_KEY` | Yes (prod) | App secret key |

---

## 🏆 Hackathon Demo Transactions

After running `seed_demo.py`, these are pre-loaded and ready:

| ID | Scenario | Expected Score | Story |
|---|---|---|---|
| `demo-fraud-001-clear` | Clear Fraud | ~92% | ₹87,500 jewelry in Singapore at 2am, unknown device |
| `demo-fp-002-legit` | False Positive | ~74% | ₹45,000 travel booking, but known device + normal hour |
| `demo-medium-003-borderline` | Borderline | ~55% | ₹12,800 electronics late night, familiar device |
| `demo-critical-004-velocity` | Velocity Attack | ~96% | ₹1,50,000 wire transfer from New York, 14 txns in 24h |
| `demo-safe-005-routine` | Safe | ~12% | ₹2,200 grocery, known everything |

---

## 📄 License

MIT — built for the hackathon. Go win. 🚀
