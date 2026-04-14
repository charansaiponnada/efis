"""
ExplainerAgent — Agent 2 of the A2A pipeline.
Primary: Gemini 2.5 Flash (google-genai SDK)
Fallback 1: Ollama (local llama3.1)
Fallback 2: Deterministic rule-based explanation from SHAP values
"""

import os
import json
import httpx
from typing import Optional

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")
FRAUD_THRESHOLD = float(os.getenv("FRAUD_THRESHOLD", "0.70"))

SYSTEM_PROMPT = """You are EFIS, an expert fraud intelligence assistant embedded in a banking investigation platform.
Your role is to explain fraud model decisions clearly, concisely, and accurately to trained fraud analysts.
- Be direct. No hedging or filler language.
- Structure every response exactly as specified in JSON.
- Ground explanations in the provided feature data — never hallucinate signals.
- When signals are ambiguous, acknowledge uncertainty explicitly.
- Tone: professional, precise, actionable.
- Respond ONLY with valid JSON. No markdown, no extra text."""


def build_prompt(tx: dict, model_output: dict) -> str:
    top = model_output.get("top_features", [])
    stabilizing = model_output.get("stabilizing_features", [])
    top_str = ", ".join([f["label"] for f in top]) if top else "None identified"
    stabilizing_str = ", ".join([f["label"] for f in stabilizing]) if stabilizing else "None identified"

    return f"""Transaction Details:
- Transaction ID: {tx.get('transaction_id')}
- Amount: {tx.get('currency', 'INR')} {tx.get('amount')} (deviation: {tx.get('amount_deviation', 0):.2f}sigma from user mean)
- Location: {tx.get('location')} (geo mismatch: {tx.get('geo_mismatch', False)})
- Device: {'Unknown device' if tx.get('device_mismatch') else 'Known device'}
- Time: {tx.get('timestamp')} (hour anomaly: {tx.get('hour_anomaly', False)})
- Merchant: {tx.get('merchant_category')} (risk score: {tx.get('merchant_risk_score', 0.1):.2f})
- Channel: {tx.get('channel', 'web')}

Model Signals:
- Risk Score: {model_output.get('risk_score')} (threshold: {FRAUD_THRESHOLD})
- Confidence: {model_output.get('confidence')}
- Top Fraud Signals: {top_str}
- Stabilizing Signals: {stabilizing_str}

Task:
1. Write a 2-3 sentence plain English explanation of why this transaction was flagged.
2. List the top 3 contributing factors with brief reasoning for each.
3. Write a counterfactual: what would need to change for this NOT to be flagged?
4. Provide a risk severity: Critical (>=0.9), High (>=0.75), Medium (>=0.5), Low (<0.5).
5. Suggest 2-3 specific next investigation steps.

Respond ONLY with this JSON structure:
{{
  "explanation": "string",
  "key_factors": [{{"factor": "string", "reasoning": "string"}}],
  "risk_summary": "string",
  "risk_severity": "Critical|High|Medium|Low",
  "counterfactual": "string",
  "recommended_actions": ["string"]
}}"""


def rule_based_explanation(tx: dict, model_output: dict) -> dict:
    """Deterministic fallback when all LLMs are unavailable."""
    top = model_output.get("top_features", [])
    stabilizing = model_output.get("stabilizing_features", [])
    score = model_output.get("risk_score", 0)

    signal_names = [f["label"] for f in top] if top else ["multiple anomalous signals"]
    primary = signal_names[0] if signal_names else "anomalous patterns"

    if score >= 0.9:
        severity = "Critical"
    elif score >= 0.75:
        severity = "High"
    elif score >= 0.5:
        severity = "Medium"
    else:
        severity = "Low"

    explanation = (
        f"This transaction was flagged with a risk score of {score:.2f} due to {', '.join(signal_names[:3])}. "
        f"The primary driver is {primary}, which deviates significantly from the user's established behavioral baseline."
    )

    if stabilizing:
        stab_names = [f["label"] for f in stabilizing[:2]]
        counterfactual = (
            f"Despite the fraud signals, {' and '.join(stab_names)} suggest possible legitimacy. "
            f"If the flagged signals were normalized, the risk score would fall below the fraud threshold."
        )
    else:
        counterfactual = "No strong stabilizing signals were identified — manual review recommended."

    return {
        "explanation": explanation,
        "key_factors": [
            {"factor": f["label"], "reasoning": f"SHAP contribution: {f['shap_value']:.3f}"}
            for f in top[:3]
        ],
        "risk_summary": f"{severity} risk transaction. Score {score:.2f} exceeds threshold of {FRAUD_THRESHOLD}.",
        "risk_severity": severity,
        "counterfactual": counterfactual,
        "recommended_actions": [
            "Verify customer identity via secondary authentication",
            "Check for additional recent transactions from same device or location",
            "Contact customer if amount exceeds daily limit policy",
        ],
    }


def _parse_llm_json(text: str) -> Optional[dict]:
    text = text.strip()
    if text.startswith("```"):
        parts = text.split("```")
        text = parts[1] if len(parts) > 1 else text
        if text.startswith("json"):
            text = text[4:]
    try:
        return json.loads(text.strip())
    except Exception:
        return None


async def call_gemini(prompt: str) -> Optional[dict]:
    if not GEMINI_API_KEY:
        return None
    try:
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config={
                "system_instruction": SYSTEM_PROMPT,
                "temperature": 0.2,
            },
        )
        text = response.text or ""
        return _parse_llm_json(text)
    except Exception as e:
        print(f"[ExplainerAgent] Gemini failed: {e}")
        return None


async def call_ollama(prompt: str) -> Optional[dict]:
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": f"{SYSTEM_PROMPT}\n\n{prompt}",
                    "stream": False,
                    "format": "json",
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return _parse_llm_json(data.get("response", ""))
    except Exception as e:
        print(f"[ExplainerAgent] Ollama failed: {e}")
        return None


class ExplainerAgent:
    name = "ExplainerAgent"

    async def run(self, transaction: dict, model_output: dict) -> dict:
        prompt = build_prompt(transaction, model_output)
        provider = "rule_based"
        result = None

        # Try Gemini first
        result = await call_gemini(prompt)
        if result:
            provider = "gemini"
        else:
            # Fallback to Ollama only if Gemini unavailable/failed
            result = await call_ollama(prompt)
            if result:
                provider = "ollama"
            else:
                # Final fallback: deterministic rule-based
                result = rule_based_explanation(transaction, model_output)

        return {
            "agent": self.name,
            "transaction_id": transaction.get("transaction_id"),
            "llm_provider": provider,
            **result,
        }
