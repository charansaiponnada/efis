"""
ReporterAgent — Agent 4 of the A2A pipeline.
Assembles structured report from all agents and generates PDF.
"""

import os
import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)


SEVERITY_COLORS = {
    "Critical": colors.HexColor("#DC2626"),
    "High": colors.HexColor("#EA580C"),
    "Medium": colors.HexColor("#D97706"),
    "Low": colors.HexColor("#16A34A"),
}


class ReporterAgent:
    name = "ReporterAgent"

    async def run(
        self,
        transaction: dict,
        detect_result: dict,
        explain_result: dict,
        investigate_result: dict,
    ) -> dict:
        report = {
            "case_number": f"EFIS-{transaction.get('transaction_id', 'UNKNOWN')[:8].upper()}",
            "generated_at": datetime.utcnow().isoformat(),
            "transaction": {
                "id": transaction.get("transaction_id"),
                "user_id": transaction.get("user_id"),
                "amount": transaction.get("amount"),
                "currency": transaction.get("currency", "INR"),
                "timestamp": str(transaction.get("timestamp")),
                "location": transaction.get("location"),
                "merchant_category": transaction.get("merchant_category"),
                "channel": transaction.get("channel", "web"),
            },
            "fraud_analysis": {
                "risk_score": detect_result.get("risk_score"),
                "confidence": detect_result.get("confidence"),
                "flagged": detect_result.get("flagged"),
                "risk_severity": explain_result.get("risk_severity"),
                "top_features": detect_result.get("top_features", []),
                "stabilizing_features": detect_result.get("stabilizing_features", []),
            },
            "explanation": {
                "text": explain_result.get("explanation"),
                "key_factors": explain_result.get("key_factors", []),
                "risk_summary": explain_result.get("risk_summary"),
                "counterfactual": explain_result.get("counterfactual"),
                "recommended_actions": explain_result.get("recommended_actions", []),
                "generated_by": explain_result.get("llm_provider", "rule_based"),
            },
            "user_context": {
                "history_summary": investigate_result.get("user_history_summary"),
                "similar_flagged_count": investigate_result.get("similar_flagged_count", 0),
            },
        }

        pdf_bytes = generate_pdf(report)
        report["pdf_bytes"] = pdf_bytes

        return {
            "agent": self.name,
            "report": report,
        }


def generate_pdf(report: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    story = []

    # Title
    title_style = ParagraphStyle("title", parent=styles["Title"], fontSize=18, spaceAfter=4)
    sub_style = ParagraphStyle("sub", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#6B7280"))
    h2_style = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=13, spaceBefore=16, spaceAfter=6)
    body_style = ParagraphStyle("body", parent=styles["Normal"], fontSize=10, leading=14)
    bold_style = ParagraphStyle("bold", parent=styles["Normal"], fontSize=10, fontName="Helvetica-Bold")

    story.append(Paragraph("EFIS Fraud Intelligence Report", title_style))
    story.append(Paragraph(f"Case: {report['case_number']} | Generated: {report['generated_at'][:19]}", sub_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E5E7EB"), spaceAfter=12))

    # Transaction Summary
    story.append(Paragraph("Transaction Summary", h2_style))
    tx = report["transaction"]
    tx_data = [
        ["Transaction ID", tx["id"]],
        ["User ID", tx["user_id"]],
        ["Amount", f"{tx['currency']} {tx['amount']:,.2f}"],
        ["Timestamp", tx["timestamp"]],
        ["Location", tx["location"]],
        ["Merchant", tx["merchant_category"]],
        ["Channel", tx["channel"]],
    ]
    tx_table = Table(tx_data, colWidths=[4 * cm, 13 * cm])
    tx_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F9FAFB")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(tx_table)

    # Risk Analysis
    story.append(Paragraph("Risk Analysis", h2_style))
    fa = report["fraud_analysis"]
    severity = fa.get("risk_severity", "High")
    sev_color = SEVERITY_COLORS.get(severity, colors.HexColor("#EA580C"))

    risk_data = [
        ["Risk Score", f"{fa['risk_score']:.4f}"],
        ["Confidence", f"{fa['confidence']:.4f}"],
        ["Flagged", "YES" if fa["flagged"] else "NO"],
        ["Severity", severity],
    ]
    risk_table = Table(risk_data, colWidths=[4 * cm, 13 * cm])
    risk_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F9FAFB")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
        ("TEXTCOLOR", (1, 3), (1, 3), sev_color),
        ("FONTNAME", (1, 3), (1, 3), "Helvetica-Bold"),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(risk_table)

    # AI Explanation
    story.append(Paragraph("AI Explanation", h2_style))
    exp = report["explanation"]
    story.append(Paragraph(exp.get("text", ""), body_style))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Key Factors", bold_style))
    for kf in exp.get("key_factors", []):
        story.append(Paragraph(f"• <b>{kf['factor']}</b>: {kf['reasoning']}", body_style))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Counterfactual Analysis", bold_style))
    story.append(Paragraph(exp.get("counterfactual", ""), body_style))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Recommended Actions", bold_style))
    for action in exp.get("recommended_actions", []):
        story.append(Paragraph(f"• {action}", body_style))

    # User Context
    story.append(Paragraph("User Behavioral Context", h2_style))
    uc = report["user_context"]
    story.append(Paragraph(uc.get("history_summary", "No history available."), body_style))

    # Footer
    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#E5E7EB")))
    story.append(Paragraph(
        f"Generated by EFIS — Explainable Fraud Intelligence System | LLM: {exp.get('generated_by', 'N/A')} | {report['generated_at'][:19]}",
        ParagraphStyle("footer", parent=styles["Normal"], fontSize=8, textColor=colors.HexColor("#9CA3AF"))
    ))

    doc.build(story)
    return buffer.getvalue()
