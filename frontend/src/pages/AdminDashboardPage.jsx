import React, { useEffect, useState } from "react";
import { CheckCircle2, CloudRain, ShieldCheck, UserCheck, Users } from "lucide-react";
import { DashboardLayout } from "../components/Layout";
import { Badge, formatKg } from "../components/Badge";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

export default function AdminDashboardPage() {
  const { activeCommunity, refreshCommunityState } = useAuth();
  const [members, setMembers] = useState([]);
  const [actions, setActions] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [alertTitle, setAlertTitle] = useState("");
  const [alertType, setAlertType] = useState("HEAVY_RAIN");
  const [alertAdvice, setAlertAdvice] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const isAdmin = activeCommunity?.member_role === "ADMIN";

  const load = async () => {
    if (!activeCommunity) return;
    const [m, a, al] = await Promise.all([
      api.listMembers(activeCommunity.id),
      api.listActions(activeCommunity.id),
      api.listWeatherAlerts(activeCommunity.id),
    ]);
    setMembers(m);
    setActions(a);
    setAlerts(al);
  };

  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, [activeCommunity]);

  const handleApproveMember = async (mid) => {
    try {
      await api.updateMember(activeCommunity.id, mid, { status: "ACTIVE" });
      setMsg("Member verified and activated!");
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleVerifyAction = async (action) => {
    try {
      await api.verifyAction(action.id, {
        verified_saving_kg: action.estimated_saving_kg,
        points_awarded: 60,
      });
      setMsg(`Verified "${action.title}"! ${action.estimated_saving_kg} kg CO₂e added to avoided impact & +60 pts awarded.`);
      await Promise.all([load(), refreshCommunityState()]);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCreateAlert = async (e) => {
    e.preventDefault();
    try {
      await api.createWeatherAlert(activeCommunity.id, {
        community_id: activeCommunity.id,
        alert_type: alertType,
        severity: "MODERATE",
        title: alertTitle,
        message: "Admin-issued commute resilience notice (simulated demo feed).",
        travel_advice: alertAdvice,
      });
      setAlertTitle("");
      setAlertAdvice("");
      setMsg("Weather advisory published to community dashboard.");
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleToggleAlert = async (id) => {
    try {
      await api.toggleWeatherAlert(id);
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  if (!isAdmin) {
    return (
      <DashboardLayout title="Admin Console" subtitle="Administrator access required">
        <div className="gc-card p-8 text-center text-sm text-slate-600">
          Switch to an administrator account (<code>admin@greencircle.edu</code>) or create a new
          community to access member approvals, action verification, and weather advisory controls.
        </div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout
      title="Admin Console"
      subtitle={`Manage ${activeCommunity?.name} · Invite Code: ${activeCommunity?.invite_code}`}
    >
      {msg && <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{msg}</div>}
      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}

      {/* Member Management */}
      <div className="gc-card p-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Users className="h-5 w-5 text-brand-700" />
            <h2 className="text-base font-bold text-slate-900">Members & Access Verification</h2>
          </div>
          <Badge tone="slate">{members.length} members</Badge>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="py-2.5 px-3">Name</th>
                <th className="py-2.5 px-3">Email</th>
                <th className="py-2.5 px-3">Role</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3 text-right">Verified Pts</th>
                <th className="py-2.5 px-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {members.map((m) => (
                <tr key={m.id}>
                  <td className="py-3 px-3 font-semibold text-slate-900">{m.name}</td>
                  <td className="py-3 px-3 text-slate-600">{m.email}</td>
                  <td className="py-3 px-3"><Badge tone={m.role === "ADMIN" ? "purple" : "slate"}>{m.role}</Badge></td>
                  <td className="py-3 px-3"><Badge tone={m.status === "ACTIVE" ? "green" : "amber"}>{m.status}</Badge></td>
                  <td className="py-3 px-3 text-right font-bold">{m.eco_points}</td>
                  <td className="py-3 px-3 text-right">
                    {m.status === "PENDING" ? (
                      <button onClick={() => handleApproveMember(m.id)} className="gc-btn-primary !py-1 !px-2.5 !text-[11px]">
                        <UserCheck className="h-3 w-3" /> Approve
                      </button>
                    ) : (
                      <span className="text-[11px] text-slate-400">Verified</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Action Verification Queue */}
      <div className="gc-card p-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-brand-700" />
            <h2 className="text-base font-bold text-slate-900">Verify Completed Climate Actions</h2>
          </div>
          <Badge tone="amber">{actions.filter((a) => a.action_status === "COMPLETED").length} awaiting review</Badge>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="py-2.5 px-3">Action</th>
                <th className="py-2.5 px-3">Owner</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3 text-right">Est. Saving</th>
                <th className="py-2.5 px-3">Evidence</th>
                <th className="py-2.5 px-3 text-right">Verify</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {actions.map((a) => (
                <tr key={a.id}>
                  <td className="py-3 px-3 font-semibold text-slate-900">{a.title}</td>
                  <td className="py-3 px-3 text-slate-600">{a.user_name}</td>
                  <td className="py-3 px-3">
                    <Badge tone={a.action_status === "VERIFIED" ? "green" : a.action_status === "COMPLETED" ? "amber" : "blue"}>
                      {a.action_status}
                    </Badge>
                  </td>
                  <td className="py-3 px-3 text-right">{formatKg(a.estimated_saving_kg)}</td>
                  <td className="py-3 px-3 text-slate-500 max-w-xs truncate">{a.evidence_note || "—"}</td>
                  <td className="py-3 px-3 text-right">
                    {a.action_status !== "VERIFIED" ? (
                      <button onClick={() => handleVerifyAction(a)} className="gc-btn-primary !py-1 !px-2.5 !text-[11px]">
                        <CheckCircle2 className="h-3 w-3" /> Verify (+60 pts)
                      </button>
                    ) : (
                      <span className="text-[11px] font-semibold text-emerald-700">Verified ✓</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Supporting Resilience Feature: Manage Weather Advisories */}
      <div className="gc-card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <CloudRain className="h-5 w-5 text-sky-600" />
            <h2 className="text-base font-bold text-slate-900">Weather Travel Advisories</h2>
            <Badge tone="blue">Supporting Feature · Simulated</Badge>
          </div>
        </div>

        <form onSubmit={handleCreateAlert} className="grid sm:grid-cols-12 gap-3">
          <select className="gc-input sm:col-span-2" value={alertType} onChange={(e) => setAlertType(e.target.value)}>
            <option value="HEAVY_RAIN">Heavy Rain</option>
            <option value="HEAT">Heat Alert</option>
          </select>
          <input className="gc-input sm:col-span-4" required placeholder="Advisory Title" value={alertTitle} onChange={(e) => setAlertTitle(e.target.value)} />
          <input className="gc-input sm:col-span-4" required placeholder="Recommended commute advice" value={alertAdvice} onChange={(e) => setAlertAdvice(e.target.value)} />
          <button className="gc-btn-primary sm:col-span-2">Publish</button>
        </form>

        <div className="space-y-2">
          {alerts.map((al) => (
            <div key={al.id} className="rounded-xl border border-slate-200 p-3 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div>
                <div className="font-bold text-slate-900">
                  {al.title} <Badge tone={al.is_active ? "green" : "slate"} className="ml-1">{al.is_active ? "ACTIVE" : "HIDDEN"}</Badge>
                </div>
                <div className="text-slate-500 mt-0.5">{al.travel_advice}</div>
              </div>
              <button onClick={() => handleToggleAlert(al.id)} className="gc-btn-secondary !py-1 !px-2.5 !text-[11px]">
                {al.is_active ? "Deactivate" : "Activate"}
              </button>
            </div>
          ))}
        </div>
      </div>
    </DashboardLayout>
  );
}
