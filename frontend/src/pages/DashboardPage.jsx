import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  Calendar,
  Car,
  CloudRain,
  Flame,
  Gauge,
  Leaf,
  Sparkles,
  Sun,
  TrendingDown,
  User,
} from "lucide-react";
import { DashboardLayout } from "../components/Layout";
import { Badge, CATEGORY_COLORS, formatKg } from "../components/Badge";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

export default function DashboardPage() {
  const { activeCommunity } = useAuth();
  const [summary, setSummary] = useState(null);
  const [hotspots, setHotspots] = useState(null);
  const [recs, setRecs] = useState([]);
  const [events, setEvents] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!activeCommunity) return;
    let alive = true;
    const load = async () => {
      try {
        const [s, h, r, ev, al] = await Promise.all([
          api.carbonSummary(activeCommunity.id),
          api.emissionHotspots(activeCommunity.id),
          api.listRecommendations(activeCommunity.id),
          api.listEvents(activeCommunity.id),
          api.listWeatherAlerts(activeCommunity.id),
        ]);
        if (!alive) return;
        setSummary(s);
        setHotspots(h);
        setRecs(r);
        setEvents(ev);
        setAlerts(al.filter((a) => a.is_active));
      } catch (err) {
        if (alive) setError(err.message);
      }
    };
    load();
    return () => {
      alive = false;
    };
  }, [activeCommunity]);

  const topHotspot = summary?.top_hotspot;
  const upcomingEvents = events.filter((e) => e.status === "UPCOMING").slice(0, 3);
  const topRecs = recs.slice(0, 3);

  return (
    <DashboardLayout
      title="Resident Dashboard"
      subtitle={`${activeCommunity?.name || "Community"} · Measure → Identify → Recommend → Act → Verify → Reduce`}
      headerRight={
        <Link to="/carbon" className="gc-btn-primary !py-2 !text-xs">
          <Gauge className="h-4 w-4" /> Log Activity
        </Link>
      }
    >
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>
      )}

      {/* KPI Row */}
      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="gc-card p-5">
          <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
            <span>Community Footprint</span>
            <Leaf className="h-4 w-4 text-brand-600" />
          </div>
          <div className="mt-2 text-2xl font-extrabold text-slate-900">
            {summary ? formatKg(summary.total_emissions_kg) : "—"}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            Baseline: {summary ? formatKg(summary.baseline_emissions_kg) : "—"}
          </div>
        </div>

        <div className="gc-card p-5">
          <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
            <span>My Tracked Footprint</span>
            <User className="h-4 w-4 text-sky-600" />
          </div>
          <div className="mt-2 text-2xl font-extrabold text-slate-900">
            {summary ? formatKg(summary.my_emissions_kg) : "—"}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            Verified points: <strong className="text-amber-700">{activeCommunity?.eco_points ?? 0} pts</strong>
          </div>
        </div>

        <div className="gc-card p-5 bg-gradient-to-br from-emerald-900 to-brand-800 text-white border-0">
          <div className="flex items-center justify-between text-xs font-semibold text-emerald-200">
            <span>Verified Avoided CO₂e</span>
            <TrendingDown className="h-4 w-4 text-emerald-300" />
          </div>
          <div className="mt-2 text-2xl font-extrabold">
            {summary ? formatKg(summary.avoided_emissions_kg) : "—"}
          </div>
          <div className="mt-1 text-xs text-emerald-200/90">
            Actions + Two-Way Carpools + Events
          </div>
        </div>

        <div className="gc-card p-5">
          <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
            <span>#1 Emission Hotspot</span>
            <Flame className="h-4 w-4 text-rose-500" />
          </div>
          <div className="mt-2 text-2xl font-extrabold text-slate-900">
            {topHotspot ? topHotspot.category : "—"}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            {topHotspot ? `${topHotspot.share_percent}% share (${formatKg(topHotspot.current_kg)})` : "Log activities"}
          </div>
        </div>
      </div>

      {/* Supporting Resilience Banner: Heat & Heavy-Rain Alerts */}
      {alerts.length > 0 && (
        <div className="rounded-2xl border border-sky-200 bg-sky-50/70 p-4 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-bold text-sky-900">
              <CloudRain className="h-4 w-4 text-sky-600" />
              Weather-Based Travel Advisories
              <Badge tone="blue">Supporting Feature · Simulated Feed</Badge>
            </div>
            <Link to="/carpool" className="text-xs font-semibold text-sky-800 hover:underline">
              Adjust Carpool Plan →
            </Link>
          </div>
          <div className="grid md:grid-cols-2 gap-3">
            {alerts.slice(0, 2).map((a) => (
              <div key={a.id} className="rounded-xl bg-white border border-sky-100 p-3 flex items-start gap-2.5">
                {a.alert_type === "HEAT" ? (
                  <Sun className="h-4 w-4 text-amber-500 shrink-0 mt-0.5" />
                ) : (
                  <AlertTriangle className="h-4 w-4 text-sky-600 shrink-0 mt-0.5" />
                )}
                <div className="text-xs">
                  <div className="font-bold text-slate-900">
                    {a.title}{" "}
                    <span className="font-semibold text-slate-500">
                      {a.temperature_c != null ? `· ${a.temperature_c}°C` : ""}
                      {a.rainfall_mm ? ` · ${a.rainfall_mm} mm` : ""}
                    </span>
                  </div>
                  <div className="text-slate-600 mt-0.5">{a.travel_advice}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Main grid: Hotspot Breakdown + Recommended Actions */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 gc-card p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-bold text-slate-900">Community Emission Hotspots</h2>
              <p className="text-xs text-slate-500">Current tracked period share by category</p>
            </div>
            <Link to="/impact" className="text-xs font-semibold text-brand-700 hover:underline">
              Analytics →
            </Link>
          </div>
          <div className="space-y-4">
            {(hotspots?.categories || []).map((c) => (
              <div key={c.category}>
                <div className="flex items-center justify-between text-xs mb-1.5">
                  <span className="font-semibold text-slate-800">{c.category}</span>
                  <span className="text-slate-600">
                    <strong>{formatKg(c.current_kg)}</strong> · {c.share_percent}%
                  </span>
                </div>
                <div className="h-2.5 w-full rounded-full bg-slate-100 overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all"
                    style={{
                      width: `${Math.min(100, c.share_percent)}%`,
                      backgroundColor: CATEGORY_COLORS[c.category] || "#059669",
                    }}
                  />
                </div>
              </div>
            ))}
          </div>

          <div className="mt-6 rounded-xl bg-slate-50 border border-slate-200/70 p-3.5 text-xs text-slate-600">
            <strong>Data Transparency:</strong> Methodology{" "}
            <code>{summary?.data_quality?.methodology_version || "GC-METHOD-v1.0"}</code> · Factors{" "}
            <code>{summary?.data_quality?.factor_version || "GC-EF-2026.1"}</code>.{" "}
            {summary?.data_quality?.estimated_or_simulated_records ?? 0} estimated/simulated vs{" "}
            {summary?.data_quality?.measured_records ?? 0} measured records.
          </div>
        </div>

        <div className="lg:col-span-7 gc-card p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-bold text-slate-900">Top AI-Recommended Actions</h2>
              <p className="text-xs text-slate-500">Ranked by hybrid formula S = 0.4I + 0.3F + 0.2P + 0.1C</p>
            </div>
            <Link to="/recommendations" className="text-xs font-semibold text-brand-700 hover:underline">
              View All <ArrowRight className="inline h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="space-y-3">
            {topRecs.length === 0 && (
              <div className="rounded-xl border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
                No recommendations yet.{" "}
                <Link to="/recommendations" className="font-semibold text-brand-700 underline">
                  Generate AI recommendations
                </Link>
              </div>
            )}
            {topRecs.map((rec) => (
              <div
                key={rec.id}
                className="rounded-xl border border-slate-200 p-4 hover:border-brand-300 transition"
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <Badge tone="green">{rec.category}</Badge>
                      <Badge tone={rec.status === "ACCEPTED" ? "blue" : "slate"}>{rec.status}</Badge>
                    </div>
                    <h3 className="mt-1.5 text-sm font-bold text-slate-900">{rec.title}</h3>
                  </div>
                  <div className="text-right">
                    <div className="text-xs font-semibold text-slate-500">Priority</div>
                    <div className="text-lg font-extrabold text-brand-700">{rec.priority_score}</div>
                  </div>
                </div>
                <p className="mt-1.5 text-xs text-slate-600">{rec.problem_statement}</p>
                <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-semibold text-emerald-700">
                    Est. saving: ~{formatKg(rec.estimated_saving_kg)}
                  </span>
                  <Link to="/recommendations" className="font-semibold text-brand-700 hover:underline">
                    Take Action →
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Bottom row: Active Challenges & Quick Links */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 gc-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-slate-900">Active Community Challenges</h2>
            <Link to="/campaigns" className="text-xs font-semibold text-brand-700 hover:underline">
              All Campaigns →
            </Link>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            {upcomingEvents.map((ev) => (
              <div key={ev.id} className="rounded-xl border border-slate-200 p-4">
                <div className="flex items-center justify-between gap-2">
                  <Badge tone="purple">{ev.event_type}</Badge>
                  <span className="text-xs font-semibold text-amber-700">+{ev.points_reward} pts</span>
                </div>
                <div className="mt-2 text-sm font-bold text-slate-900">{ev.title}</div>
                <div className="mt-1 text-xs text-slate-500 flex items-center gap-1.5">
                  <Calendar className="h-3.5 w-3.5" />
                  {new Date(ev.event_date).toLocaleDateString()} · {ev.registered_count} registered
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-4 gc-card p-6 flex flex-col justify-between gap-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Quick Actions</h2>
            <p className="text-xs text-slate-500 mt-0.5">Move from awareness to verified impact</p>
          </div>
          <div className="space-y-2.5">
            <Link to="/carpool" className="gc-btn-secondary w-full !justify-between">
              <span className="flex items-center gap-2"><Car className="h-4 w-4 text-brand-700" /> Match a Smart Carpool</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/recommendations" className="gc-btn-secondary w-full !justify-between">
              <span className="flex items-center gap-2"><Sparkles className="h-4 w-4 text-brand-700" /> Generate AI Plan</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/impact" className="gc-btn-secondary w-full !justify-between">
              <span className="flex items-center gap-2"><TrendingDown className="h-4 w-4 text-brand-700" /> Baseline vs Current</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
