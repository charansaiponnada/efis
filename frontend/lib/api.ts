import axios from "axios";

const API = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
  timeout: 15000,
});

export interface TransactionListItem {
  transaction_id: string;
  user_id: string;
  amount: number;
  currency: string;
  timestamp: string;
  merchant_category: string;
  location: string;
  risk_score: number | null;
  risk_severity: string | null;
  flagged: boolean | null;
  status: string;
  created_at: string;
}

export interface TransactionDetail extends TransactionListItem {
  device_id: string;
  channel: string;
  device_mismatch: boolean;
  explanation_text: string | null;
  key_factors: { factor: string; reasoning: string }[] | null;
  counterfactual: string | null;
  recommended_actions: string[] | null;
  top_features: FeatureContribution[] | null;
  stabilizing_features: FeatureContribution[] | null;
  confidence: number | null;
  analyst_note: string | null;
  reviewed_at: string | null;
}

export interface FeatureContribution {
  name: string;
  label: string;
  shap_value: number;
  raw_value: number;
  direction: "fraud" | "legitimate";
}

export interface DashboardStats {
  total_flagged_today: number;
  avg_risk_score: number;
  false_positive_rate: number;
  avg_investigation_time_sec: number;
  total_transactions: number;
  pending_review: number;
}

export const api = {
  getTransactions: (params?: Record<string, any>) =>
    API.get("/transactions", { params }).then((r) => r.data),

  getStats: () =>
    API.get("/transactions/stats").then((r) => r.data as DashboardStats),

  getTransaction: (id: string) =>
    API.get(`/transactions/${id}`).then((r) => r.data as TransactionDetail),

  analystAction: (id: string, action: string, note?: string) =>
    API.patch(`/transactions/${id}/action`, {
      action,
      analyst_id: "analyst_001",
      note,
    }).then((r) => r.data),

  getReport: (id: string) =>
    API.get(`/report/${id}`).then((r) => r.data),

  exportPDF: (id: string) =>
    API.post(`/report/${id}/export`, {}, { responseType: "blob" }).then((r) => r.data),

  ingest: (tx: any) =>
    API.post("/ingest", tx).then((r) => r.data),
};

export function severityBadge(s: string | null) {
  const map: Record<string, string> = {
    Critical: "badge-critical",
    High: "badge-high",
    Medium: "badge-medium",
    Low: "badge-low",
  };
  return map[s ?? ""] ?? "badge-low";
}

export function statusBadge(s: string) {
  return `badge-${s}`;
}

export function riskColor(score: number) {
  if (score >= 0.9) return "text-red-400";
  if (score >= 0.75) return "text-orange-400";
  if (score >= 0.5) return "text-amber-400";
  return "text-emerald-400";
}

export function formatAmount(amount: number, currency = "INR") {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(amount);
}

export function formatDate(ts: string) {
  return new Date(ts).toLocaleString("en-IN", {
    day: "2-digit", month: "short", year: "numeric",
    hour: "2-digit", minute: "2-digit",
  });
}
