"use client";
import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import {
  ArrowLeft, AlertTriangle, CheckCircle, XCircle,
  ArrowUpRight, FileText, Shield, Brain, GitBranch,
  MapPin, Smartphone, Clock, ShoppingBag, Download, Loader2
} from "lucide-react";
import {
  api, TransactionDetail, FeatureContribution,
  severityBadge, statusBadge, riskColor, formatAmount, formatDate,
} from "@/lib/api";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell
} from "recharts";
import { clsx } from "clsx";

export default function TransactionDetailPage() {
  const router = useRouter();
  const params = useParams();
  const id = params?.id as string;

  const [tx, setTx] = useState<TransactionDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState("");
  const [note, setNote] = useState("");
  const [pdfLoading, setPdfLoading] = useState(false);
  const [toast, setToast] = useState("");

  useEffect(() => {
    if (!id) return;
    api.getTransaction(id)
      .then(setTx)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [id]);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(""), 3000);
  };

  const doAction = async (action: string) => {
    if (!tx) return;
    setActionLoading(action);
    try {
      await api.analystAction(tx.transaction_id, action, note || undefined);
      const updated = await api.getTransaction(tx.transaction_id);
      setTx(updated);
      showToast(`Marked as ${action.replace(/_/g, " ")}`);
    } catch (e) {
      showToast("Action failed — try again");
    } finally {
      setActionLoading("");
    }
  };

  const exportPDF = async () => {
    if (!tx) return;
    setPdfLoading(true);
    try {
      const blob = await api.exportPDF(tx.transaction_id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `EFIS-${tx.transaction_id.slice(0, 8)}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
      showToast("PDF exported");
    } catch {
      showToast("PDF export failed");
    } finally {
      setPdfLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <Loader2 size={24} className="animate-spin text-indigo-400" />
      </div>
    );
  }

  if (!tx) {
    return (
      <div className="p-6 text-slate-400">
        Transaction not found.{" "}
        <button onClick={() => router.back()} className="text-indigo-400 hover:underline">Go back</button>
      </div>
    );
  }

  const topFeatures = tx.top_features || [];
  const stabilizing = tx.stabilizing_features || [];
  const allFeatures = [...topFeatures, ...stabilizing];

  const chartData = allFeatures.map((f) => ({
    name: f.label.length > 20 ? f.label.slice(0, 18) + "…" : f.label,
    value: Math.abs(f.shap_value),
    direction: f.direction,
  }));

  return (
    <div className="p-6 space-y-6 max-w-6xl">
      {/* Toast */}
      {toast && (
        <div className="fixed top-4 right-4 bg-slate-800 border border-slate-700 text-slate-200 text-sm px-4 py-3 rounded-xl shadow-xl z-50 animate-pulse">
          {toast}
        </div>
      )}

      {/* Header */}
      <div className="flex items-center gap-4">
        <button onClick={() => router.back()} className="p-2 rounded-lg hover:bg-slate-800 transition-colors">
          <ArrowLeft size={18} className="text-slate-400" />
        </button>
        <div className="flex-1">
          <div className="flex items-center gap-3 flex-wrap">
            <h1 className="text-lg font-semibold text-white font-mono">
              {tx.transaction_id.slice(0, 20)}…
            </h1>
            {tx.risk_severity && <span className={severityBadge(tx.risk_severity)}>{tx.risk_severity} Risk</span>}
            <span className={statusBadge(tx.status)}>{tx.status.replace(/_/g, " ")}</span>
          </div>
          <p className="text-sm text-slate-500 mt-0.5">{formatDate(tx.created_at)}</p>
        </div>
        <button onClick={exportPDF} disabled={pdfLoading} className="btn-secondary flex items-center gap-2">
          {pdfLoading ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}
          Export PDF
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* LEFT: Summary + Actions */}
        <div className="space-y-4">
          {/* Risk Score Gauge */}
          <div className="card p-5">
            <p className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-4">Risk Score</p>
            <div className="flex items-center gap-4">
              <RiskGauge score={tx.risk_score ?? 0} />
              <div>
                <p className={clsx("text-3xl font-bold", riskColor(tx.risk_score ?? 0))}>
                  {((tx.risk_score ?? 0) * 100).toFixed(0)}%
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Confidence: {((tx.confidence ?? 0) * 100).toFixed(0)}%
                </p>
                <p className="text-xs text-slate-500">
                  Threshold: 70%
                </p>
              </div>
            </div>
          </div>

          {/* Transaction Summary */}
          <div className="card p-5 space-y-3">
            <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Transaction Details</p>
            <Detail icon={<ShoppingBag size={13} />} label="Amount" value={formatAmount(tx.amount, tx.currency)} strong />
            <Detail icon={<MapPin size={13} />} label="Location" value={tx.location} />
            <Detail icon={<Smartphone size={13} />} label="Device" value={tx.device_mismatch ? "Unknown device" : "Known device"} warn={!!tx.device_mismatch} />
            <Detail icon={<Clock size={13} />} label="Channel" value={tx.channel} />
            <Detail icon={<ShoppingBag size={13} />} label="Merchant" value={tx.merchant_category.replace(/_/g, " ")} />
            <div className="pt-2 border-t border-slate-800">
              <p className="text-xs text-slate-600 font-mono">{tx.user_id}</p>
            </div>
          </div>

          {/* Analyst Actions */}
          <div className="card p-5 space-y-3">
            <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Analyst Actions</p>
            <textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Add investigation note..."
              className="w-full bg-slate-800 border border-slate-700 rounded-lg text-sm text-slate-200 placeholder-slate-600 px-3 py-2 resize-none h-20 focus:outline-none focus:border-indigo-500"
            />
            <div className="grid grid-cols-2 gap-2">
              <ActionBtn label="Approve" icon={<CheckCircle size={14} />} action="approve" color="green" loading={actionLoading} onClick={() => doAction("approve")} />
              <ActionBtn label="Escalate" icon={<ArrowUpRight size={14} />} action="escalate" color="orange" loading={actionLoading} onClick={() => doAction("escalate")} />
              <ActionBtn label="False Positive" icon={<XCircle size={14} />} action="false_positive" color="purple" loading={actionLoading} onClick={() => doAction("false_positive")} />
              <ActionBtn label="Save Note" icon={<FileText size={14} />} action="note" color="blue" loading={actionLoading} onClick={() => doAction("note")} />
            </div>
          </div>
        </div>

        {/* CENTER + RIGHT: AI Explanation */}
        <div className="lg:col-span-2 space-y-4">
          {/* AI Explanation */}
          {tx.explanation_text && (
            <div className="card p-5">
              <div className="flex items-center gap-2 mb-3">
                <Brain size={16} className="text-indigo-400" />
                <p className="text-sm font-medium text-slate-200">AI Explanation</p>
              </div>
              <p className="text-sm text-slate-300 leading-relaxed">{tx.explanation_text}</p>

              {tx.key_factors && tx.key_factors.length > 0 && (
                <div className="mt-4 space-y-2">
                  <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Key Factors</p>
                  {tx.key_factors.map((kf, i) => (
                    <div key={i} className="flex gap-3 p-3 bg-slate-800/50 rounded-lg">
                      <span className="text-red-400 text-xs font-bold mt-0.5">#{i + 1}</span>
                      <div>
                        <p className="text-xs font-medium text-slate-200">{kf.factor}</p>
                        <p className="text-xs text-slate-400 mt-0.5">{kf.reasoning}</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Feature Importance Chart */}
          {chartData.length > 0 && (
            <div className="card p-5">
              <div className="flex items-center gap-2 mb-4">
                <Shield size={16} className="text-indigo-400" />
                <p className="text-sm font-medium text-slate-200">Feature Intelligence (SHAP)</p>
              </div>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={chartData} layout="vertical" margin={{ left: 8, right: 20 }}>
                  <XAxis type="number" tick={{ fontSize: 10, fill: "#64748b" }} axisLine={false} tickLine={false} />
                  <YAxis type="category" dataKey="name" tick={{ fontSize: 11, fill: "#94a3b8" }} axisLine={false} tickLine={false} width={140} />
                  <Tooltip
                    contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8, fontSize: 12 }}
                    formatter={(v: any) => [v.toFixed(4), "SHAP value"]}
                  />
                  <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                    {chartData.map((d, i) => (
                      <Cell key={i} fill={d.direction === "fraud" ? "#f87171" : "#34d399"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <div className="flex gap-4 mt-3">
                <span className="flex items-center gap-1.5 text-xs text-slate-500">
                  <span className="w-2.5 h-2.5 rounded-full bg-red-400 inline-block" />Fraud signals
                </span>
                <span className="flex items-center gap-1.5 text-xs text-slate-500">
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 inline-block" />Stabilizing signals
                </span>
              </div>
            </div>
          )}

          {/* Reasoning Timeline */}
          <div className="card p-5">
            <div className="flex items-center gap-2 mb-4">
              <GitBranch size={16} className="text-indigo-400" />
              <p className="text-sm font-medium text-slate-200">Reasoning Timeline</p>
            </div>
            <div className="space-y-3">
              {topFeatures.map((f, i) => (
                <TimelineStep key={i} step={i + 1} label={f.label} value={f.shap_value} type="fraud" />
              ))}
              <div className="flex items-center gap-3 pt-2 border-t border-slate-800">
                <div className={clsx(
                  "px-3 py-1.5 rounded-lg text-xs font-bold",
                  (tx.risk_score ?? 0) >= 0.7
                    ? "bg-red-500/20 text-red-400 border border-red-500/30"
                    : "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
                )}>
                  Final: {tx.risk_severity?.toUpperCase()} — Score {((tx.risk_score ?? 0) * 100).toFixed(0)}%
                </div>
              </div>
            </div>
          </div>

          {/* Counterfactual */}
          {tx.counterfactual && (
            <div className="card p-5 border-amber-500/20 bg-amber-500/5">
              <div className="flex items-center gap-2 mb-3">
                <AlertTriangle size={16} className="text-amber-400" />
                <p className="text-sm font-medium text-amber-300">Counterfactual Insight</p>
              </div>
              <p className="text-sm text-amber-200/80 leading-relaxed">{tx.counterfactual}</p>
            </div>
          )}

          {/* Recommended Actions */}
          {tx.recommended_actions && tx.recommended_actions.length > 0 && (
            <div className="card p-5">
              <p className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-3">Recommended Actions</p>
              <div className="space-y-2">
                {tx.recommended_actions.map((a, i) => (
                  <div key={i} className="flex gap-3 items-start">
                    <span className="w-5 h-5 rounded-full bg-indigo-600/20 text-indigo-400 text-xs flex items-center justify-center flex-shrink-0 mt-0.5 font-medium">
                      {i + 1}
                    </span>
                    <p className="text-sm text-slate-300">{a}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function Detail({ icon, label, value, strong, warn }: {
  icon: React.ReactNode; label: string; value: string; strong?: boolean; warn?: boolean;
}) {
  return (
    <div className="flex items-center justify-between">
      <div className="flex items-center gap-2 text-slate-500 text-xs">
        {icon}
        <span>{label}</span>
      </div>
      <span className={clsx(
        "text-xs font-medium",
        strong ? "text-white" : warn ? "text-orange-400" : "text-slate-300"
      )}>{value}</span>
    </div>
  );
}

function RiskGauge({ score }: { score: number }) {
  const pct = Math.min(score, 1);
  const color = score >= 0.9 ? "#f87171" : score >= 0.75 ? "#fb923c" : score >= 0.5 ? "#fbbf24" : "#34d399";
  const r = 30, cx = 40, cy = 40;
  const circumference = Math.PI * r;
  const offset = circumference * (1 - pct);

  return (
    <svg width="80" height="50" viewBox="0 0 80 50">
      <path d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`} fill="none" stroke="#1e293b" strokeWidth="6" strokeLinecap="round" />
      <path d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`} fill="none" stroke={color} strokeWidth="6" strokeLinecap="round"
        strokeDasharray={circumference} strokeDashoffset={offset} style={{ transition: "stroke-dashoffset 0.5s ease" }} />
    </svg>
  );
}

function TimelineStep({ step, label, value, type }: {
  step: number; label: string; value: number; type: "fraud" | "legit";
}) {
  return (
    <div className="flex items-center gap-3">
      <div className="flex-shrink-0 w-6 h-6 rounded-full bg-red-500/20 border border-red-500/30 flex items-center justify-center">
        <span className="text-[10px] font-bold text-red-400">{step}</span>
      </div>
      <div className="flex-1 h-px bg-slate-800" />
      <div className="bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-1.5">
        <p className="text-xs text-red-300">{label}</p>
        <p className="text-[10px] text-red-400/70">SHAP: +{value.toFixed(3)}</p>
      </div>
    </div>
  );
}

function ActionBtn({ label, icon, action, color, loading, onClick }: {
  label: string; icon: React.ReactNode; action: string; color: string; loading: string; onClick: () => void;
}) {
  const colors: Record<string, string> = {
    green: "bg-emerald-500/10 border-emerald-500/20 text-emerald-400 hover:bg-emerald-500/20",
    orange: "bg-orange-500/10 border-orange-500/20 text-orange-400 hover:bg-orange-500/20",
    purple: "bg-purple-500/10 border-purple-500/20 text-purple-400 hover:bg-purple-500/20",
    blue: "bg-blue-500/10 border-blue-500/20 text-blue-400 hover:bg-blue-500/20",
  };
  return (
    <button
      onClick={onClick}
      disabled={!!loading}
      className={clsx(
        "flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg border text-xs font-medium transition-colors",
        colors[color],
        loading && "opacity-50 cursor-not-allowed"
      )}
    >
      {loading === action ? <Loader2 size={12} className="animate-spin" /> : icon}
      {label}
    </button>
  );
}
