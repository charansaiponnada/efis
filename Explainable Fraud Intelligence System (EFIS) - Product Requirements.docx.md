# **Explainable Fraud Intelligence System (EFIS)**

### **Product Requirements Document**

 

## **1\. Product Overview**

EFIS is an AI-powered decision-support co-pilot that transforms opaque fraud detection outputs into real-time, interpretable intelligence. By fusing a traditional ML fraud model with a generative AI reasoning layer, EFIS enables fraud analysts to investigate faster, compliance officers to audit with confidence, and customers to experience fewer false positives. It turns "Transaction flagged" into "Here's exactly why, here's what to do next, and here's your compliance-ready report."

 

## **2\. Problem Statement**

Modern banking fraud detection runs on gradient-boosted models and neural networks that are highly accurate but fundamentally opaque. When a transaction is flagged, the system says *yes* or *no* — it doesn't say *why*. This creates a cascade of downstream failures:

 

* **Analysts** spend 5–15 minutes per transaction manually reconstructing reasoning

* **False positive rates** of 60–80% drain investigator bandwidth and damage customer relationships

* **Regulators** demand explainability under GDPR Article 22, SR 11-7, and model risk management frameworks — silence isn't an option

* **Customers** lose trust when legitimate transactions are declined with no explanation

 

EFIS directly solves every layer of this problem.

 

 

## **3\. Goals and Non-Goals**

### **Goals**

* Generate real-time, structured natural language explanations for every fraud prediction

* Reduce analyst investigation time by ≥ 30% through AI-guided triage

* Surface top contributing features with counterfactual context ("why it was flagged" \+ "why it might not be fraud")

* Auto-generate compliance-ready PDF/JSON reports with full audit trails

* Demonstrate measurable false positive reduction through explainability-informed decisions

* Provide a multi-agent AI pipeline: detection → explanation → investigation suggestion → report

 

### **Non-Goals**

* Production banking infrastructure or real-time transaction processing at scale

* Regulatory certification or live deployment in financial environments

* Customer-facing interfaces (analyst and compliance team only)

 

 

## **4\. Target Users and Personas**

### **Fraud Analyst — "The Investigator"**

* Reviews 50–200 flagged transactions daily

* Needs fast, clear reasoning to approve / reject / escalate in under 90 seconds

* Pain point: spending most of their time on false positives

* Success metric: investigation time cut in half

 

### **Compliance Officer — "The Auditor"**

* Audits fraud decision trails for regulatory submissions

* Needs structured, immutable, traceable reports

* Pain point: manually reconstructing decision rationale from scattered data

* Success metric: one-click report generation with zero manual curation

 

### **Fraud Operations Manager — "The Strategist" *(stretch persona)***

* Monitors aggregate patterns across fraud types and geographies

* Needs trend dashboards and model performance insights

* Success metric: identifies emerging fraud vectors before they spike

 

 

## **5\. Use Cases and User Journeys**

### **UC-01: AI-Assisted Fraud Investigation**

1\. Analyst opens dashboard → sees transactions ranked by risk score

2\. Selects a high-risk transaction

3\. System displays: fraud score, top 3 contributing features (with SHAP values), natural language explanation, counterfactual insight, and recommended next actions

4\. Analyst reviews, tags decision (approve / escalate / dismiss false positive), adds note

5\. Decision is logged to audit trail

 

### **UC-02: False Positive Triage**

1\. Analyst reviews transaction flagged at 0.71 risk score

2\. EFIS highlights stabilizing signals: "Device consistent with user history," "Amount within 1σ of typical spend"

3\. Counterfactual panel explains: "If location were consistent, risk score would drop to 0.31"

4\. Analyst marks as legitimate — false positive loop broken in under 60 seconds

 

### **UC-03: Compliance Report Generation**

1\. Compliance officer selects one or multiple transactions

2\. Clicks "Generate Report"

3\. System produces: structured JSON \+ formatted PDF with transaction summary, risk rationale, feature breakdown, counterfactual reasoning, analyst actions taken, and timestamp audit trail

4\. Exported and attached to regulatory submission

 

### **UC-04: Aggregate Fraud Pattern Analysis *(stretch)***

1\. Manager views dashboard trend charts: false positive rate over time, top fraud vectors this week, model confidence distribution

2\. Drills into a fraud cluster — EFIS identifies shared features (e.g., "14 transactions share geo-anomaly \+ new device pattern")

3\. Exports pattern summary for fraud strategy meeting

 

 

## **6\. Functional Requirements**

### **6.1 Transaction Ingestion API**

**Endpoint:** POST /ingest

 **Required Fields:**

           
    {      
      "transaction\_id": "string",      
      "user\_id": "string",      
      "amount": "float",      
      "timestamp": "ISO 8601 datetime",      
      "location": "string (city/country or lat-long)",      
      "device\_id": "string",      
      "merchant\_category": "string (MCC code or label)",      
      "ip\_address": "string (optional)",      
      "channel": "string (web | mobile | ATM | POS)"      
    }      
         

 **Validation:**

* Reject missing required fields with 400 Bad Request and descriptive error

* Sanitize all string inputs

* Flag and quarantine malformed timestamps

 

 

### **6.2 Fraud Detection Model**

**Model:** XGBoost Classifier (pre-trained on synthetic labeled dataset)

 

**Feature Engineering:**

 

| Feature | Description |
| :---- | :---- |
| amount\_deviation | z-score of amount vs. user 90-day mean |
| tx\_frequency\_24h | transaction count in last 24 hours for user |
| geo\_mismatch | haversine distance from user's typical location cluster |
| device\_mismatch | boolean: device\_id not in user's known device set |
| hour\_anomaly | transaction outside user's typical active hours (±2σ) |
| merchant\_risk\_score | pre-computed MCC-level fraud frequency score (0–1) |
| velocity\_spike | amount spike \> 3× user mean in rolling 1h window |
| new\_payee | boolean: first transaction to this merchant |

   
**Output:**

           
    {      
      "risk\_score": 0.87,      
      "flagged": true,      
      "confidence": 0.91,      
      "top\_features": \[      
        {"name": "geo\_mismatch", "shap\_value": 0.34, "direction": "fraud"},      
        {"name": "device\_mismatch", "shap\_value": 0.29, "direction": "fraud"},      
        {"name": "amount\_deviation", "shap\_value": 0.18, "direction": "fraud"}      
      \],      
      "stabilizing\_features": \[      
        {"name": "merchant\_risk\_score", "shap\_value": \-0.12, "direction": "legitimate"},      
        {"name": "tx\_frequency\_24h", "shap\_value": \-0.08, "direction": "legitimate"}      
      \]      
    }      
         

 

 

### **6.3 Explainability Engine (LLM Layer)**

**Model:** Claude claude-sonnet-4-20250514 via Anthropic API (or equivalent)

 

**System Prompt:**

           
    You are EFIS, an expert fraud intelligence assistant embedded in a banking investigation platform.      
    Your role is to explain fraud model decisions clearly, concisely, and accurately to trained fraud analysts.      
    \- Be direct. No hedging or filler language.      
    \- Structure every response exactly as specified.      
    \- Ground explanations in the provided feature data — never hallucinate signals.      
    \- When signals are ambiguous, acknowledge uncertainty explicitly.      
    \- Tone: professional, precise, actionable.      
         

 

**User Prompt Template:**

           
    Transaction Details:      
    \- Transaction ID: {transaction\_id}      
    \- Amount: {currency}{amount} ({deviation}σ from user mean)      
    \- Location: {location} (user typically transacts in {home\_location})      
    \- Device: {device\_match\_status}      
    \- Time: {timestamp} ({hour\_anomaly\_description})      
    \- Merchant: {merchant\_name} ({merchant\_category})      
    \- Channel: {channel}      
           
    Model Signals:      
    \- Risk Score: {risk\_score} (threshold: 0.70)      
    \- Confidence: {confidence}      
    \- Top Fraud Signals: {top\_features\_json}      
    \- Stabilizing Signals: {stabilizing\_features\_json}      
           
    Task:      
    1\. Write a 2–3 sentence plain English explanation of why this transaction was flagged.      
    2\. List the top 3 contributing factors with brief reasoning for each.      
    3\. Write a counterfactual: what would need to change for this NOT to be flagged?      
    4\. Provide a risk severity interpretation: Critical / High / Medium / Low.      
    5\. Suggest 2–3 specific next investigation steps for the analyst.      
           
    Output Format (strict JSON):      
    {      
      "explanation": "string",      
      "key\_factors": \[{"factor": "string", "reasoning": "string"}\],      
      "counterfactual": "string",      
      "risk\_severity": "Critical | High | Medium | Low",      
      "recommended\_actions": \["string"\]      
    }      
         

 

**Fallback:** If LLM call fails or times out (\> 3s), return a deterministic rule-based explanation generated from SHAP values — e.g., *"Transaction flagged due to location anomaly (primary signal), unknown device, and amount 3.2× user average."*

 

 

### **6.4 Counterfactual Module ("Why Not Fraud")**

**Logic:**

1\. Identify all features with negative SHAP values (stabilizing signals)

2\. Compare anomalous signals against user's behavioral baseline

3\. Generate a minimum-edit counterfactual: what single feature change would drop risk below 0.70?

 

**Output Example:**

"Despite the location and device anomalies, the merchant category (grocery, low risk score: 0.08) and normal transaction frequency suggest routine behavior. If the device were recognized, the risk score would fall from 0.87 to an estimated 0.53 — below the fraud threshold."

 

 

### **6.5 Multi-Agent Investigation Pipeline *(Differentiator Feature)***

Chain of agents for deep investigation:

 

**Agent 1 — Detector:** Runs fraud model, returns risk score \+ features

 

**Agent 2 — Explainer:** LLM generates explanation, counterfactual, severity

 

**Agent 3 — Investigator:** LLM searches user's transaction history for patterns, surfaces prior similar events, asks: *"Has this user had geo-anomalies before that turned out legitimate?"*

 

**Agent 4 — Reporter:** Assembles structured report from outputs of Agents 1–3, formats for export

 

**Orchestration:** LangChain or custom async pipeline; each agent can be invoked independently or as a full chain.

 

 

### **6.6 Report Generation**

**Formats:** JSON (API-consumable) \+ PDF (human-readable, export-ready)

 

**Report Contents:**

* Transaction summary

* Risk score \+ confidence \+ severity rating

* Natural language explanation

* Top features with SHAP values and directional indicators

* Counterfactual reasoning

* Analyst actions taken \+ timestamp

* Full audit trail (who reviewed, when, what decision)

* Auto-generated case number

 

 

### **6.7 Dashboard**

**Transaction Table Columns:**  
Transaction ID | User ID | Amount | Timestamp | Risk Score | Severity | Status | Assigned Analyst

 

**Filters:** High Risk (≥0.8) | Medium (0.5–0.79) | Low (\<0.5) | Flagged | Reviewed | False Positive

 

**Sorting:** Risk score (desc), timestamp (desc), amount (desc)

 

**Bulk Actions:** Export selected | Assign to analyst | Mark as reviewed

 

 

## **7\. UX/UI Design Specifications**

### **Screen 1: Dashboard**

* Real-time transaction table with color-coded severity badges (red/amber/green)

* Summary stat cards: Total Flagged Today | Avg Risk Score | False Positive Rate | Avg Investigation Time

* Risk score sparkline trend (last 7 days)

* Quick filter tabs: All | High Risk | Pending Review | Resolved

 

 

### **Screen 2: Transaction Detail — Investigation Workspace**

**Layout:** Three-column (or tabbed on mobile)

 

**Panel A — Transaction Summary**

* Amount, merchant, location, device, channel, timestamp

* Risk score gauge (animated 0–1 arc)

* Severity badge

 

**Panel B — AI Explanation**

* 2–3 sentence natural language explanation

* Counterfactual insight card (highlighted in amber)

* Risk severity indicator

 

**Panel C — Feature Intelligence**

* Feature importance bar chart (SHAP values)

* Fraud signals in red badges, stabilizing signals in green badges

* Reasoning Timeline: Step-by-step reconstruction of the model's decision path

 

**Action Bar:** Approve | Escalate | Mark as False Positive | Add Note | Generate Report

 

 

### **Screen 3: Reasoning Timeline**

**Visual Step-by-Step Decision Path:**

           
    Step 1 → Amount anomaly detected (2.8σ above user mean)      
    Step 2 → Location mismatch (482km from home cluster)        
    Step 3 → Unknown device ID      
    Step 4 → Night-time transaction (outside user's active window)      
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━      
    Final: HIGH RISK — Score: 0.87      
         

 

 

### **Screen 4: Report Panel**

* Preview of structured report (rendered inline)

* Export as PDF | Export as JSON

* Case number \+ analyst name \+ timestamp auto-populated

 

 

### **Screen 5: Analytics Dashboard *(Stretch)***

* False positive rate trend over time (line chart)

* Fraud type distribution (donut chart)

* Model confidence histogram

* Top flagged merchant categories

 

 

## **8\. System Architecture**

### **Stack**

* **Frontend:** React \+ TailwindCSS \+ Recharts (data viz)

* **Backend:** FastAPI (Python)

* **Fraud Model Service:** XGBoost \+ SHAP (scikit-learn pipeline)

* **LLM Service:** Anthropic API (Claude) or OpenAI, with LangChain orchestration

* **Database:** MongoDB (transaction store) \+ Redis (caching, session)

* **Queue:** Celery \+ Redis for async report generation

* **Deployment:** Docker \+ Docker Compose (demo) / AWS ECS or Railway (cloud)

 

### **Data Flow**

           
    \[Transaction Input\]      
          ↓      
    \[FastAPI Ingest Layer\] → Validate & normalize      
          ↓      
    \[Fraud Model Service\] → XGBoost inference \+ SHAP      
          ↓      
    \[LLM Explainability Service\] → Explanation \+ Counterfactual \+ Actions      
          ↓      
    \[Multi-Agent Pipeline\] → Investigator agent (history check)      
          ↓      
    \[API Response\] → Frontend renders: score \+ explanation \+ features \+ timeline      
          ↓      
    \[Report Generation Service\] → PDF \+ JSON on demand      
         

 

 

## **9\. Data Models**

### **Transaction**

           
    {      
      "transaction\_id": "string",      
      "user\_id": "string",      
      "amount": "float",      
      "currency": "string",      
      "timestamp": "datetime",      
      "location": "string",      
      "device\_id": "string",      
      "merchant\_category": "string",      
      "channel": "string",      
      "ip\_address": "string"      
    }      
         

 

### **Fraud Output**

           
    {      
      "risk\_score": "float (0–1)",      
      "confidence": "float (0–1)",      
      "flagged": "boolean",      
      "top\_features": "list\[FeatureContribution\]",      
      "stabilizing\_features": "list\[FeatureContribution\]",      
      "model\_version": "string"      
    }      
         

 

### **Explanation Output**

           
    {      
      "explanation\_text": "string",      
      "key\_factors": "list\[{factor, reasoning}\]",      
      "risk\_summary": "string",      
      "risk\_severity": "Critical | High | Medium | Low",      
      "counterfactual": "string",      
      "recommended\_actions": "list\[string\]"      
    }      
         

 

### **Audit Log**

           
    {      
      "transaction\_id": "string",      
      "analyst\_id": "string",      
      "action": "approve | escalate | false\_positive | note",      
      "timestamp": "datetime",      
      "note": "string",      
      "report\_generated": "boolean"      
    }      
         

 

 

## **10\. API Design**

### **POST /predict**

Input: transaction data  
Output: risk\_score, confidence, flagged, top\_features, stabilizing\_features

 

### **POST /explain**

Input: model output \+ transaction context  
Output: explanation\_text, key\_factors, counterfactual, severity, recommended\_actions

 

### **POST /investigate**

Input: user\_id, transaction\_id  
Output: behavioral context, prior anomalies, pattern summary (multi-agent)

 

### **GET /report/{transaction\_id}**

Output: structured JSON report

 

### **POST /report/{transaction\_id}/export**

Output: PDF download

 

### **GET /transactions**

Query params: risk\_min, risk\_max, status, from, to, limit, offset  
Output: paginated transaction list

 

### **PATCH /transactions/{id}/action**

Input: { action, analyst\_id, note }  
Output: updated audit trail

 

 

## **11\. Edge Cases and Failure Handling**

 

| Scenario | Handling |
| :---- | :---- |
| Missing required fields | 400 Bad Request with field-level validation errors |
| LLM timeout (\> 3s) | Fallback to deterministic SHAP-based rule explanation |
| LLM hallucination / off-format | JSON schema validation; retry once; fallback if still invalid |
| Model low confidence (\< 0.6) | Flag as "uncertain" — append uncertainty caveat to explanation |
| Duplicate transaction ID | Idempotent — return cached result |
| Missing user history | Explain as "insufficient behavioral baseline — treat with caution" |
| Adversarial inputs | Input sanitization layer rejects SQL/XSS patterns |

 

 

## **12\. Non-Functional Requirements**

 

| Requirement | Target |
| :---- | :---- |
| Fraud scoring latency | \< 100ms |
| Explanation generation | \< 2 seconds |
| Report generation (PDF) | \< 5 seconds |
| API uptime (demo) | 99.9% |
| Concurrent users supported | ≥ 50 |
| Horizontal scaling | Stateless FastAPI services, containerized |
| Security | TLS, input validation, no PII persistence in LLM calls |
| Accessibility | WCAG 2.1 AA compliant UI |

 

 

## **13\. Analytics and Demo Metrics**

### **Demo Metrics (Live)**

* Explanation latency \< 2 seconds ✓

* Top 3 features correctly highlighted ✓

* Counterfactual explanation generated ✓

* False positive scenario demonstrated ✓

* Compliance report exported ✓

 

### **Success Criteria**

* Judge can understand *why* a transaction was flagged in under 10 seconds

* False positive scenario is clearly, convincingly resolved by the AI explanation

* Report is exportable and audit-ready

* System recovers gracefully when LLM is unavailable

 

 

## **14\. Rollout Plan (24-Hour Hackathon)**

 

| Phase | Time | Deliverables |
| :---- | :---- | :---- |
| **Phase 1 — Foundation** | 0–6h | Backend setup, synthetic dataset generation, XGBoost model training, SHAP integration |
| **Phase 2 — AI Layer** | 6–14h | LLM integration (Anthropic API), explanation pipeline, counterfactual module, LangChain agent chain |
| **Phase 3 — Frontend** | 14–20h | React dashboard, transaction detail view, feature importance chart, reasoning timeline |
| **Phase 4 — Polish** | 20–24h | Report generation (PDF), false positive demo scenario, end-to-end testing, demo script rehearsal |

   
**Critical Path:** Model → Explanation → Dashboard → Demo scenario. Report is P1; analytics dashboard is P2.

 

 

## **15\. Risks and Mitigations**

 

| Risk | Mitigation |
| :---- | :---- |
| LLM hallucination | Structured JSON output schema \+ retry \+ deterministic fallback |
| Inconsistent SHAP values on synthetic data | Control dataset with deliberate, detectable fraud patterns |
| PDF generation complexity | Use reportlab or pdfkit with pre-built template; fallback to JSON export |
| Frontend integration time overrun | Build API-first; UI can be minimal table \+ explanation panel if needed |
| API rate limiting (Anthropic) | Cache explanations by transaction hash; batch non-urgent requests |

 

 

## **16\. Demo Script (Judge-Facing)**

**Opening line:**

"Today's fraud detection is a black box. A transaction gets flagged. Nobody knows why. The analyst guesses. The customer gets declined. The compliance officer writes a report from scratch. EFIS fixes all three problems simultaneously."

 

**Demo Flow:**

1\. Show dashboard — sorted by risk score, color-coded severity

2\. Click highest-risk transaction (pre-seeded: geo anomaly \+ new device \+ amount spike)

3\. Walk through: risk score → explanation → top 3 features → reasoning timeline

4\. Show counterfactual panel: "Here's what would need to be true for this NOT to be fraud"

5\. Click to the false positive scenario: same risk score, but stabilizing signals flip it

6\. Generate and export compliance report — one click, 3 seconds

7\. (Stretch) Show aggregate analytics: false positive rate trend dropping week-over-week

 

**Closing line:**

"EFIS doesn't replace the analyst. It gives them superpowers. Every flagged transaction comes with a complete brief — in under two seconds. That's what explainable AI looks like in production."

 

 

## **17\. Competitive Differentiators (Why This Wins)**

 

| Feature | Standard Fraud Tool | EFIS |
| :---- | :---- | :---- |
| Fraud detection | ✓ | ✓ |
| Feature importance | Basic | SHAP values with directional analysis |
| Natural language explanation | ✗ | ✓ Real-time, structured LLM explanation |
| Counterfactual reasoning | ✗ | ✓ "What would flip this decision" |
| Multi-agent investigation | ✗ | ✓ Behavioral history \+ pattern analysis |
| Compliance report | Manual | ✓ One-click, auto-generated |
| False positive intelligence | ✗ | ✓ Stabilizing signals surfaced explicitly |
| Audit trail | ✗ | ✓ Every decision logged with rationale |

 

 

*EFIS — Because "fraud detected" is not an explanation.*

## **18\. Deployment, Integration, and Final Stack**

Final Zero-Cost Stack — 100% Locked

* Frontend → Vercel (free, always on, Next.js native)  
* Backend → Koyeb (free forever, no cold start, Docker)  
* Database → Neon PostgreSQL (free, 512MB, serverless)  
* LLM Primary → Gemini 2.5 Flash(free API tier, generous limits)  
* LLM Fallback→ Ollama (local Docker only, kicks in if Gemini fails)  
* Integration → REST \+ Swagger (auto-generated, legacy-friendly)  
* Reports → ReportLab (Python, zero cost)  
* Local Demo → Docker Compose (single command, everything runs)

🗂️ Final Folder Structure

```
efis/
├── docker-compose.yml # Local: postgres + backend + frontend + ollama
├── .env.example
├── frontend/ # → Deploy to Vercel
│ ├── app/
│ │ ├── page.tsx # Dashboard
│ │ ├── transaction/[id]/ # Detail + AI explanation
│ │ └── reports/ # Report export
│ ├── components/
│ └── tailwind.config.ts
├── backend/ # → Deploy to Koyeb
│ ├── main.py
│ ├── routers/
│ │ ├── transactions.py
│ │ ├── predict.py
│ │ ├── explain.py
│ │ └── reports.py
│ ├── agents/ # A2A pipeline
│ │ ├── detector.py # XGBoost + SHAP
│ │ ├── explainer.py # Gemini → Ollama fallback
│ │ ├── investigator.py # History + pattern query
│ │ └── reporter.py # PDF + JSON assembly
│ ├── models/ # SQLAlchemy models
│ ├── schemas/ # Pydantic v2
│ ├── ml/
│ │ ├── train.py
│ │ ├── predict.py
│ │ └── data_gen.py
│ └── requirements.txt
└── data/
└── synthetic_transactions.csv
```

