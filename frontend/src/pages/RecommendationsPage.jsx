import React, { useEffect, useState } from "react";
import { CheckCircle2, Play, RefreshCw, Sparkles, XCircle } from "lucide-react";
import { DashboardLayout } from "../components/Layout";
import { Badge, formatKg } from "../components/Badge";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

export default function RecommendationsPage() {
  const { activeCommunity } = useAuth();
  const [recs, setRecs] = useState([]);
  const [actions, setActions] = useState([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    if (!activeCommunity) return;
    const [r, a] = await Promise.all([
      api.listRecommendations(activeCommunity.id),
      api.listActions(activeCommunity.id),
    ]);
    setRecs(r);
    setActions(a);
  };

  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, [activeCommunity]);

  const handleGenerate = async () => {
    setBusy(true);
    setError("");
    setMsg("");
    try {
      const updated = await api.generateRecommendations(activeCommunity.id);
      setRecs(updated);
      setMsg("Generated fresh ranked recommendations from your latest community emissions and ride data.");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleStatus = async (id, status) => {
    try {
      await api.updateRecommendationStatus(id, status);
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleStartAction = async (rec) => {
    try {
      await api.startAction(rec.id, "Started from AI Recommendations console");
      setMsg(`Action planned: "${rec.title}". Mark it complete once done so an admin can verify it.`);
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCompleteAction = async (actionId) => {
    const note = window.prompt("Optional evidence note (e.g., commute log count, meter check):", "Completed with community participants.");
    if (note === null) return;
    try {
      await api.completeAction(actionId, note);
      setMsg("Marked as COMPLETED! An administrator can now verify it in the Admin Console to award points.");
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <DashboardLayout
      title="AI Recommendations"
      subtitle="Hybrid rules + explainable priority ranking: S = 0.4I + 0.3F + 0.2P + 0.1C"
      headerRight={
        <button disabled={busy} onClick={handleGenerate} className="gc-btn-primary !py-2 !text-xs">
          <RefreshCw className={`h-4 w-4 ${busy ? "animate-spin" : ""}`} /> Regenerate Plan
        </button>
      }
    >
      {msg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {msg}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* Formula transparency banner */}
      <div className="gc-card p-4 bg-emerald-950 text-emerald-50 border-0 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-500/20 text-emerald-300 shrink-0">
            <Sparkles className="h-5 w-5" />
          </div>
          <div className="text-xs">
            <div className="font-bold text-white text-sm">Explainable Hybrid Engine (No Black-Box LLM Required)</div>
            <p className="text-emerald-200/85 mt-0.5">
              Rules identify feasible interventions, then rank them with prototype weights:{" "}
              <strong>0.4 × Impact (I)</strong> + <strong>0.3 × Feasibility (F)</strong> +{" "}
              <strong>0.2 × Participation (P)</strong> + <strong>0.1 × Data Confidence (C)</strong>.
              Weights are proposed prototype parameters, not universal scientific constants.
            </p>
          </div>
        </div>
      </div>

      {/* Recommendation Cards */}
      <div className="grid md:grid-cols-2 gap-5">
        {recs.map((rec) => (
          <div key={rec.id} className="gc-card p-6 flex flex-col justify-between gap-4">
            <div className="space-y-3">
              <div className="flex items-start justify-between gap-3">
                <div className="flex flex-wrap gap-1.5">
                  <Badge tone="green">{rec.category}</Badge>
                  <Badge
                    tone={
                      rec.status === "ACCEPTED"
                        ? "blue"
                        : rec.status === "DISMISSED"
                        ? "slate"
                        : "amber"
                    }
                  >
                    {rec.status}
                  </Badge>
                </div>
                <div className="text-right">
                  <div className="text-[10px] font-bold uppercase text-slate-400">Priority</div>
                  <div className="text-2xl font-extrabold text-brand-700 leading-none">
                    {rec.priority_score}
                  </div>
                </div>
              </div>

              <h3 className="text-base font-bold text-slate-900">{rec.title}</h3>

              <div className="rounded-xl bg-slate-50 p-3 text-xs space-y-1.5 border border-slate-100">
                <div>
                  <span className="font-bold text-slate-700">Identified Problem: </span>
                  <span className="text-slate-600">{rec.problem_statement}</span>
                </div>
                <div>
                  <span className="font-bold text-slate-700">Why Suggested: </span>
                  <span className="text-slate-600">{rec.description}</span>
                </div>
                <div>
                  <span className="font-bold text-brand-800">Next Action: </span>
                  <span className="text-slate-700">{rec.suggested_next_action}</span>
                </div>
              </div>

              {/* Score Breakdown Bars */}
              <div className="grid grid-cols-4 gap-2 text-center">
                {[
                  ["Impact (40%)", rec.impact_score, "bg-emerald-500"],
                  ["Feasibility (30%)", rec.feasibility_score, "bg-sky-500"],
                  ["Participation (20%)", rec.participation_score, "bg-violet-500"],
                  ["Confidence (10%)", rec.confidence_score, "bg-amber-500"],
                ].map(([label, val, color]) => (
                  <div key={label} className="rounded-lg bg-slate-50 p-2 border border-slate-100">
                    <div className="text-[10px] text-slate-500 truncate">{label}</div>
                    <div className="text-sm font-bold text-slate-900">{val}</div>
                    <div className="mt-1 h-1.5 rounded-full bg-slate-200 overflow-hidden">
                      <div className={`h-full ${color}`} style={{ width: `${Math.min(100, val)}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="border-t border-slate-100 pt-3 flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs font-semibold text-emerald-700">
                Est. Potential Saving: ~{formatKg(rec.estimated_saving_kg)}
              </div>
              <div className="flex items-center gap-2">
                {rec.status !== "DISMISSED" && (
                  <button
                    onClick={() => handleStatus(rec.id, "DISMISSED")}
                    className="gc-btn-secondary !py-1.5 !px-3 !text-xs"
                  >
                    <XCircle className="h-3.5 w-3.5" /> Dismiss
                  </button>
                )}
                <button
                  onClick={() => handleStartAction(rec)}
                  className="gc-btn-primary !py-1.5 !px-3 !text-xs"
                >
                  <Play className="h-3.5 w-3.5" /> Accept & Start
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Action Tracking Table */}
      <div className="gc-card p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Action Implementation Tracker</h2>
            <p className="text-xs text-slate-500">PLANNED → COMPLETED → ADMIN VERIFIED (adds to avoided CO₂e)</p>
          </div>
          <Badge tone="slate">{actions.length} tracked</Badge>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="py-2.5 px-3">Action</th>
                <th className="py-2.5 px-3">Owner</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3 text-right">Est. Saving</th>
                <th className="py-2.5 px-3 text-right">Verified Saving</th>
                <th className="py-2.5 px-3">Evidence</th>
                <th className="py-2.5 px-3 text-right">Step</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {actions.map((a) => (
                <tr key={a.id}>
                  <td className="py-3 px-3 font-semibold text-slate-900">{a.title}</td>
                  <td className="py-3 px-3 text-slate-600">{a.user_name}</td>
                  <td className="py-3 px-3">
                    <Badge
                      tone={
                        a.action_status === "VERIFIED"
                          ? "green"
                          : a.action_status === "COMPLETED"
                          ? "amber"
                          : "blue"
                      }
                    >
                      {a.action_status}
                    </Badge>
                  </td>
                  <td className="py-3 px-3 text-right">{formatKg(a.estimated_saving_kg)}</td>
                  <td className="py-3 px-3 text-right font-bold text-emerald-700">
                    {a.verified_saving_kg > 0 ? formatKg(a.verified_saving_kg) : "—"}
                  </td>
                  <td className="py-3 px-3 text-slate-500 max-w-xs truncate">{a.evidence_note || "—"}</td>
                  <td className="py-3 px-3 text-right">
                    {a.action_status === "PLANNED" ? (
                      <button
                        onClick={() => handleCompleteAction(a.id)}
                        className="gc-btn-secondary !py-1 !px-2.5 !text-[11px]"
                      >
                        <CheckCircle2 className="h-3 w-3" /> Mark Complete
                      </button>
                    ) : a.action_status === "COMPLETED" ? (
                      <span className="text-[11px] font-medium text-amber-700">Awaiting Admin Verify</span>
                    ) : (
                      <span className="text-[11px] font-semibold text-emerald-700">+{a.points_awarded} pts</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </DashboardLayout>
  );
}
