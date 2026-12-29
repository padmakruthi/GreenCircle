import React, { useEffect, useMemo, useState } from "react";
import { Car, CheckCircle2, Droplets, Info, Trash2, Zap } from "lucide-react";
import { DashboardLayout } from "../components/Layout";
import { Badge, formatKg } from "../components/Badge";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

const CATEGORIES = [
  { id: "TRANSPORT", label: "Transport", icon: Car, color: "text-emerald-700 bg-emerald-50 border-emerald-200" },
  { id: "ELECTRICITY", label: "Electricity", icon: Zap, color: "text-amber-700 bg-amber-50 border-amber-200" },
  { id: "WATER", label: "Water", icon: Droplets, color: "text-sky-700 bg-sky-50 border-sky-200" },
  { id: "WASTE", label: "Waste", icon: Trash2, color: "text-violet-700 bg-violet-50 border-violet-200" },
];

export default function CarbonAssessmentPage() {
  const { activeCommunity } = useAuth();
  const [factors, setFactors] = useState([]);
  const [activities, setActivities] = useState([]);
  const [category, setCategory] = useState("TRANSPORT");
  const [subtype, setSubtype] = useState("petrol_car");
  const [value, setValue] = useState("25");
  const [activityDate, setActivityDate] = useState(new Date().toISOString().slice(0, 10));
  const [dataQuality, setDataQuality] = useState("ESTIMATED");
  const [isBaseline, setIsBaseline] = useState(false);
  const [note, setNote] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    if (!activeCommunity) return;
    const [fList, aList] = await Promise.all([
      api.listFactors(),
      api.listCommunityActivities(activeCommunity.id),
    ]);
    setFactors(fList);
    setActivities(aList);
  };

  useEffect(() => {
    loadData().catch((e) => setError(e.message));
  }, [activeCommunity]);

  const catFactors = useMemo(
    () => factors.filter((f) => f.category === category && f.subtype !== "default"),
    [factors, category]
  );

  useEffect(() => {
    if (catFactors.length > 0 && !catFactors.some((f) => f.subtype === subtype)) {
      setSubtype(catFactors[0].subtype);
    }
  }, [catFactors, subtype]);

  const activeFactor = catFactors.find((f) => f.subtype === subtype) || catFactors[0];
  const previewCo2 = activeFactor ? Number(value || 0) * activeFactor.factor_kg_per_unit : 0;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    setSubmitting(true);
    try {
      const created = await api.submitActivity({
        community_id: activeCommunity.id,
        category,
        subtype,
        activity_value: Number(value),
        activity_date: activityDate,
        data_quality: dataQuality,
        is_baseline: isBaseline,
        note,
      });
      setMessage(
        `Logged ${created.activity_value} ${created.unit} → ${created.emissions_kg.toFixed(
          2
        )} kg CO₂e (factor snapshot ${created.factor_version})`
      );
      setNote("");
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <DashboardLayout
      title="Carbon Assessment"
      subtitle="Submit transport, electricity, water, and waste activities with transparent factor snapshots"
    >
      {message && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" /> {message}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Form */}
        <form onSubmit={handleSubmit} className="lg:col-span-6 gc-card p-6 space-y-5">
          <div>
            <h2 className="text-base font-bold text-slate-900">Record Carbon Activity</h2>
            <p className="text-xs text-slate-500">
              Emission factors are snapshotted per record so history is never silently recalculated.
            </p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            {CATEGORIES.map(({ id, label, icon: Icon, color }) => (
              <button
                type="button"
                key={id}
                onClick={() => setCategory(id)}
                className={`flex flex-col items-center gap-1.5 rounded-xl border p-3 text-xs font-semibold transition ${
                  category === id ? color : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                }`}
              >
                <Icon className="h-5 w-5" />
                {label}
              </button>
            ))}
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-semibold text-slate-700">Activity Type</label>
              <select
                className="gc-input mt-1"
                value={subtype}
                onChange={(e) => setSubtype(e.target.value)}
              >
                {catFactors.map((f) => (
                  <option key={f.id} value={f.subtype}>
                    {f.label} ({f.factor_kg_per_unit} kg/{f.unit})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-700">
                Quantity ({activeFactor?.unit || "unit"})
              </label>
              <input
                className="gc-input mt-1"
                type="number"
                step="any"
                min="0.01"
                required
                value={value}
                onChange={(e) => setValue(e.target.value)}
              />
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-semibold text-slate-700">Activity Date</label>
              <input
                className="gc-input mt-1"
                type="date"
                required
                value={activityDate}
                onChange={(e) => setActivityDate(e.target.value)}
              />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-700">Data Quality Label</label>
              <select
                className="gc-input mt-1"
                value={dataQuality}
                onChange={(e) => setDataQuality(e.target.value)}
              >
                <option value="MEASURED">Measured (meter / bill / odometer)</option>
                <option value="ESTIMATED">Estimated (self-reported)</option>
                <option value="SIMULATED">Simulated (demo / pilot test)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="text-xs font-semibold text-slate-700">Notes (optional)</label>
            <input
              className="gc-input mt-1"
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="e.g., Indiranagar → Campus commute or Hostel Block B reading"
            />
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={isBaseline}
              onChange={(e) => setIsBaseline(e.target.checked)}
              className="rounded border-slate-300 text-brand-700"
            />
            Mark this entry as historical <strong>baseline</strong> period data
          </label>

          {/* Live CO2e Preview */}
          <div className="rounded-xl bg-brand-50 border border-brand-200 p-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-brand-900">Calculated CO₂e Preview</span>
              <span className="text-xl font-extrabold text-brand-800">{previewCo2.toFixed(2)} kg CO₂e</span>
            </div>
            {activeFactor && (
              <div className="mt-1.5 text-[11px] text-brand-800/80 flex items-start gap-1.5">
                <Info className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                <span>
                  {value || 0} {activeFactor.unit} × {activeFactor.factor_kg_per_unit} kg CO₂e/{activeFactor.unit} ·
                  Source: {activeFactor.source} ({activeFactor.version})
                </span>
              </div>
            )}
          </div>

          <button disabled={submitting} className="gc-btn-primary w-full">
            {submitting ? "Submitting..." : "Submit Activity Record"}
          </button>
        </form>

        {/* Reference Factor Table */}
        <div className="lg:col-span-6 gc-card p-6 space-y-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Documented Emission Factor Library</h2>
            <p className="text-xs text-slate-500">
              Published reference factors used for auditable CO₂e calculations (version <code>GC-EF-2026.1</code>).
            </p>
          </div>
          <div className="overflow-x-auto max-h-[420px]">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-slate-50 text-slate-500">
                <tr>
                  <th className="py-2 px-2">Category</th>
                  <th className="py-2 px-2">Subtype</th>
                  <th className="py-2 px-2 text-right">Factor</th>
                  <th className="py-2 px-2">Source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {factors
                  .filter((f) => f.subtype !== "default")
                  .map((f) => (
                    <tr key={f.id}>
                      <td className="py-2.5 px-2 font-semibold text-slate-700">{f.category}</td>
                      <td className="py-2.5 px-2 text-slate-800">{f.label}</td>
                      <td className="py-2.5 px-2 text-right font-mono font-semibold text-brand-800">
                        {f.factor_kg_per_unit} / {f.unit}
                      </td>
                      <td className="py-2.5 px-2 text-slate-500">{f.source}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Activity Log */}
      <div className="gc-card p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-bold text-slate-900">Community Activity Ledger</h2>
          <Badge tone="slate">{activities.length} records shown</Badge>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="py-2.5 px-3">Date</th>
                <th className="py-2.5 px-3">Member</th>
                <th className="py-2.5 px-3">Category</th>
                <th className="py-2.5 px-3">Input</th>
                <th className="py-2.5 px-3 text-right">CO₂e</th>
                <th className="py-2.5 px-3">Period</th>
                <th className="py-2.5 px-3">Quality</th>
                <th className="py-2.5 px-3">Factor Snapshot</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {activities.map((a) => (
                <tr key={a.id} className="hover:bg-slate-50/70">
                  <td className="py-2.5 px-3 whitespace-nowrap">{a.activity_date}</td>
                  <td className="py-2.5 px-3 font-medium text-slate-800">{a.user_name}</td>
                  <td className="py-2.5 px-3">
                    <Badge tone="green">{a.category}</Badge>
                  </td>
                  <td className="py-2.5 px-3">
                    {a.activity_value} {a.unit}
                  </td>
                  <td className="py-2.5 px-3 text-right font-bold text-slate-900">
                    {formatKg(a.emissions_kg)}
                  </td>
                  <td className="py-2.5 px-3">
                    <Badge tone={a.is_baseline ? "slate" : "blue"}>
                      {a.is_baseline ? "BASELINE" : "CURRENT"}
                    </Badge>
                  </td>
                  <td className="py-2.5 px-3">
                    <Badge tone={a.data_quality === "MEASURED" ? "green" : "amber"}>
                      {a.data_quality}
                    </Badge>
                  </td>
                  <td className="py-2.5 px-3 text-slate-500 font-mono">
                    {a.emission_factor} ({a.factor_version})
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
