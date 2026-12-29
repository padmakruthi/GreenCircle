import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Download, Info, Sliders } from "lucide-react";
import { DashboardLayout } from "../components/Layout";
import { Badge, CATEGORY_COLORS, formatKg } from "../components/Badge";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

export default function ImpactAnalyticsPage() {
  const { activeCommunity } = useAuth();
  const [impact, setImpact] = useState(null);
  const [monthly, setMonthly] = useState([]);
  const [scenario, setScenario] = useState(null);
  const [sliders, setSliders] = useState({
    carpool_adoption_pct: 35,
    electricity_cut_pct: 15,
    waste_compost_pct: 50,
    water_cut_pct: 10,
  });
  const [error, setError] = useState("");

  useEffect(() => {
    if (!activeCommunity) return;
    Promise.all([
      api.impact(activeCommunity.id),
      api.monthlyImpact(activeCommunity.id),
    ])
      .then(([imp, mon]) => {
        setImpact(imp);
        setMonthly(mon.monthly || []);
      })
      .catch((e) => setError(e.message));
  }, [activeCommunity]);

  useEffect(() => {
    if (!activeCommunity) return;
    const t = setTimeout(() => {
      api
        .impactScenario(activeCommunity.id, sliders)
        .then(setScenario)
        .catch(() => {});
    }, 150);
    return () => clearTimeout(t);
  }, [activeCommunity, sliders]);

  const handleDownloadReport = async () => {
    try {
      const report = await api.impactReport(activeCommunity.id);
      const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `greencircle-impact-report-${activeCommunity.invite_code}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message);
    }
  };

  const pieData = (impact?.categories || []).filter((c) => c.current_kg > 0);

  return (
    <DashboardLayout
      title="Impact Analytics"
      subtitle="Transparent comparison of baseline vs current emissions, avoided CO₂e & what-if scenarios"
      headerRight={
        <button onClick={handleDownloadReport} className="gc-btn-secondary !py-2 !text-xs">
          <Download className="h-4 w-4" /> Export Impact Report (JSON)
        </button>
      }
    >
      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}

      {/* Top Comparison Strip */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="gc-card p-5">
          <div className="text-xs font-semibold text-slate-500">Baseline Emissions</div>
          <div className="mt-1 text-2xl font-extrabold text-slate-900">{impact ? formatKg(impact.baseline_kg) : "—"}</div>
          <div className="text-[11px] text-slate-500 mt-0.5">Historical reference period</div>
        </div>
        <div className="gc-card p-5">
          <div className="text-xs font-semibold text-slate-500">Current Tracked Emissions</div>
          <div className="mt-1 text-2xl font-extrabold text-slate-900">{impact ? formatKg(impact.current_kg) : "—"}</div>
          <div className="text-[11px] text-slate-500 mt-0.5">Active community logs</div>
        </div>
        <div className="gc-card p-5 bg-emerald-900 text-white border-0">
          <div className="text-xs font-semibold text-emerald-200">Verified Avoided CO₂e</div>
          <div className="mt-1 text-2xl font-extrabold">{impact ? formatKg(impact.verified_avoided_kg) : "—"}</div>
          <div className="text-[11px] text-emerald-200/85 mt-0.5">
            {impact?.verified_actions_count ?? 0} actions · {impact?.verified_carpool_trips ?? 0} rides · {impact?.verified_event_attendances ?? 0} events
          </div>
        </div>
        <div className="gc-card p-5">
          <div className="text-xs font-semibold text-slate-500">Estimated Potential Saving</div>
          <div className="mt-1 text-2xl font-extrabold text-amber-700">
            {impact ? formatKg(impact.estimated_potential_saving_kg) : "—"}
          </div>
          <div className="text-[11px] text-slate-500 mt-0.5">If active AI suggestions complete</div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 gc-card p-6">
          <h2 className="text-base font-bold text-slate-900">Baseline vs Current Emissions by Category</h2>
          <p className="text-xs text-slate-500 mb-4">Values in kg CO₂e · clearly distinguishing historical baseline vs current logs</p>
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={impact?.categories || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="baseline_kg" name="Baseline (kg CO₂e)" fill="#94a3b8" radius={[6, 6, 0, 0]} />
                <Bar dataKey="current_kg" name="Current (kg CO₂e)" fill="#059669" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-5 gc-card p-6">
          <h2 className="text-base font-bold text-slate-900">Current Category Share</h2>
          <p className="text-xs text-slate-500 mb-4">Identifies primary emission hotspots at a glance</p>
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={pieData}
                  dataKey="current_kg"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={95}
                  paddingAngle={3}
                  label={({ category, share_percent }) => `${category} ${share_percent}%`}
                >
                  {pieData.map((entry) => (
                    <Cell key={entry.category} fill={CATEGORY_COLORS[entry.category] || "#059669"} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Monthly Trend */}
      <div className="gc-card p-6">
        <h2 className="text-base font-bold text-slate-900">Monthly Emissions Trend</h2>
        <p className="text-xs text-slate-500 mb-4">Tracks baseline vs ongoing monthly emissions across categories</p>
        <div className="h-[280px]">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={monthly}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="month" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line type="monotone" dataKey="baseline_kg" name="Baseline (kg CO₂e)" stroke="#64748b" strokeWidth={2} strokeDasharray="4 4" />
              <Line type="monotone" dataKey="current_kg" name="Current (kg CO₂e)" stroke="#059669" strokeWidth={3} />
              <Line type="monotone" dataKey="TRANSPORT" name="Transport" stroke="#10b981" strokeWidth={1.5} />
              <Line type="monotone" dataKey="ELECTRICITY" name="Electricity" stroke="#d97706" strokeWidth={1.5} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Improved Feature: Future Impact Estimate Scenario Calculator */}
      <div className="gc-card p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sliders className="h-5 w-5 text-brand-700" />
            <h2 className="text-base font-bold text-slate-900">Future Impact Estimator (Scenario Calculator)</h2>
            <Badge tone="blue">Improved · Deterministic Estimate</Badge>
          </div>
          <span className="text-xs text-slate-500">Not a trained ML forecast</span>
        </div>

        <div className="grid lg:grid-cols-12 gap-6 items-center">
          <div className="lg:col-span-7 space-y-4">
            {[
              ["carpool_adoption_pct", "Carpool / Transit Shift Adoption", "50% displacement assumption"],
              ["electricity_cut_pct", "Electricity Peak Reduction", "Power-down + LED + setpoint"],
              ["waste_compost_pct", "Organic Waste Diverted to Compost", "~85% factor drop vs landfill"],
              ["water_cut_pct", "Water Heating / Leak Reduction", "Low-flow & solar check"],
            ].map(([key, label, hint]) => (
              <div key={key}>
                <div className="flex justify-between text-xs mb-1">
                  <span className="font-semibold text-slate-800">{label}</span>
                  <span className="font-bold text-brand-700">{sliders[key]}%</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={sliders[key]}
                  onChange={(e) => setSliders((s) => ({ ...s, [key]: Number(e.target.value) }))}
                  className="w-full accent-brand-700"
                />
                <div className="text-[11px] text-slate-400">{hint}</div>
              </div>
            ))}
          </div>

          <div className="lg:col-span-5 rounded-2xl bg-brand-50 border border-brand-200 p-5 space-y-3">
            <div className="text-xs font-bold uppercase tracking-wider text-brand-800">Projected Possible Saving</div>
            <div className="text-3xl font-extrabold text-brand-900">
              {scenario ? formatKg(scenario.projected_saving_kg) : "—"}
            </div>
            <div className="text-xs text-brand-800">
              Estimated <strong>{scenario?.projected_reduction_percent ?? 0}%</strong> reduction from current logged total (
              {scenario ? formatKg(scenario.current_total_kg) : "—"} →{" "}
              {scenario ? formatKg(scenario.projected_footprint_kg) : "—"}).
            </div>
            <div className="rounded-xl bg-white/80 p-3 text-xs text-slate-700 border border-brand-100">
              Annualized potential: <strong>{scenario ? formatKg(scenario.annualized_saving_kg) : "—"}/year</strong> (≈{" "}
              {scenario?.illustrative_tree_years ?? 0} mature tree-years reference).
            </div>
            <div className="flex items-start gap-1.5 text-[11px] text-brand-900/75">
              <Info className="h-3.5 w-3.5 shrink-0 mt-0.5" />
              <span>{scenario?.disclaimer}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Transparency Footer */}
      {impact?.transparency_note && (
        <div className="rounded-xl bg-slate-100 border border-slate-200 px-4 py-3 text-xs text-slate-600">
          <strong>Methodology Note ({impact.methodology_version} / {impact.factor_version}):</strong>{" "}
          {impact.transparency_note}
        </div>
      )}
    </DashboardLayout>
  );
}
