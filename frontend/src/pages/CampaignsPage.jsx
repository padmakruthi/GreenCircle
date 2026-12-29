import React, { useEffect, useState } from "react";
import { Calendar, CheckCircle2, MapPin, Plus, Users } from "lucide-react";
import { DashboardLayout } from "../components/Layout";
import { Badge, formatKg } from "../components/Badge";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

export default function CampaignsPage() {
  const { activeCommunity, refreshCommunityState } = useAuth();
  const isAdmin = activeCommunity?.member_role === "ADMIN";

  const [events, setEvents] = useState([]);
  const [showCreate, setShowCreate] = useState(false);
  const [title, setTitle] = useState("");
  const [eventType, setEventType] = useState("NO_VEHICLE_DAY");
  const [location, setLocation] = useState("");
  const [description, setDescription] = useState("");
  const [eventDate, setEventDate] = useState(
    new Date(Date.now() + 7 * 24 * 3600 * 1000).toISOString().slice(0, 16)
  );
  const [savingPerPerson, setSavingPerPerson] = useState(3.2);
  const [pointsReward, setPointsReward] = useState(50);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    if (!activeCommunity) return;
    setEvents(await api.listEvents(activeCommunity.id));
  };

  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, [activeCommunity]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.createEvent({
        community_id: activeCommunity.id,
        title,
        event_type: eventType,
        location,
        description,
        event_date: new Date(eventDate).toISOString(),
        estimated_saving_kg_per_participant: Number(savingPerPerson),
        points_reward: Number(pointsReward),
      });
      setTitle("");
      setDescription("");
      setShowCreate(false);
      setMsg("Community campaign created!");
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRegister = async (id) => {
    setError("");
    try {
      await api.registerEvent(id);
      setMsg("Registered for campaign!");
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAttendance = async (id) => {
    setError("");
    try {
      await api.recordAttendance(id);
      setMsg("Attendance recorded! Verified eco points and estimated avoided CO₂e updated.");
      await Promise.all([load(), refreshCommunityState()]);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <DashboardLayout
      title="Community Campaigns"
      subtitle="Coordinate No-Vehicle Days, Green Marathons, Plantation Drives & Energy Audits"
      headerRight={
        isAdmin && (
          <button onClick={() => setShowCreate((s) => !s)} className="gc-btn-primary !py-2 !text-xs">
            <Plus className="h-4 w-4" /> Create Campaign
          </button>
        )
      }
    >
      {msg && <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{msg}</div>}
      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}

      {showCreate && isAdmin && (
        <form onSubmit={handleCreate} className="gc-card p-6 grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div className="sm:col-span-2 lg:col-span-3 text-base font-bold text-slate-900">New Campaign / Event</div>
          <input className="gc-input" required placeholder="Campaign Title" value={title} onChange={(e) => setTitle(e.target.value)} />
          <select className="gc-input" value={eventType} onChange={(e) => setEventType(e.target.value)}>
            <option value="NO_VEHICLE_DAY">No-Vehicle Day</option>
            <option value="MARATHON">Green Marathon</option>
            <option value="PLANTATION">Plantation Drive</option>
            <option value="ENERGY_AUDIT">Energy Audit</option>
            <option value="WORKSHOP">Awareness Workshop</option>
          </select>
          <input className="gc-input" required placeholder="Location / Venue" value={location} onChange={(e) => setLocation(e.target.value)} />
          <input className="gc-input" type="datetime-local" required value={eventDate} onChange={(e) => setEventDate(e.target.value)} />
          <input className="gc-input" type="number" step="0.1" min="0" value={savingPerPerson} onChange={(e) => setSavingPerPerson(e.target.value)} placeholder="Est. CO2e kg / participant" />
          <input className="gc-input" type="number" min="0" value={pointsReward} onChange={(e) => setPointsReward(e.target.value)} placeholder="Points reward" />
          <textarea className="gc-input sm:col-span-2 lg:col-span-3" rows={2} placeholder="Campaign details and goals..." value={description} onChange={(e) => setDescription(e.target.value)} />
          <div className="sm:col-span-2 lg:col-span-3 flex justify-end">
            <button className="gc-btn-primary">Publish Campaign</button>
          </div>
        </form>
      )}

      <div className="grid md:grid-cols-2 gap-5">
        {events.map((ev) => (
          <div key={ev.id} className="gc-card p-6 flex flex-col justify-between gap-4">
            <div className="space-y-2.5">
              <div className="flex items-center justify-between gap-2">
                <div className="flex gap-1.5">
                  <Badge tone="purple">{ev.event_type}</Badge>
                  <Badge tone={ev.status === "COMPLETED" ? "slate" : "green"}>{ev.status}</Badge>
                </div>
                <span className="text-xs font-bold text-amber-700">+{ev.points_reward} pts</span>
              </div>
              <h3 className="text-lg font-bold text-slate-900">{ev.title}</h3>
              <p className="text-sm text-slate-600 leading-relaxed">{ev.description}</p>
              <div className="flex flex-wrap gap-4 text-xs text-slate-500 pt-1">
                <span className="flex items-center gap-1"><Calendar className="h-3.5 w-3.5" /> {new Date(ev.event_date).toLocaleString([], { dateStyle: "medium", timeStyle: "short" })}</span>
                <span className="flex items-center gap-1"><MapPin className="h-3.5 w-3.5" /> {ev.location}</span>
                <span className="flex items-center gap-1"><Users className="h-3.5 w-3.5" /> {ev.registered_count} registered · {ev.attended_count} attended</span>
              </div>
            </div>

            <div className="border-t border-slate-100 pt-3 flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold text-emerald-700">
                Est. ~{formatKg(ev.estimated_saving_kg_per_participant)} CO₂e / participant
              </span>
              <div className="flex items-center gap-2">
                {!ev.user_status && (
                  <button onClick={() => handleRegister(ev.id)} className="gc-btn-primary !py-1.5 !px-3 !text-xs">
                    Register
                  </button>
                )}
                {ev.user_status === "REGISTERED" && (
                  <button onClick={() => handleAttendance(ev.id)} className="gc-btn-secondary !py-1.5 !px-3 !text-xs !border-brand-400 !text-brand-800">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Record Attendance
                  </button>
                )}
                {ev.user_status === "ATTENDED" && (
                  <Badge tone="green">Attended ✓</Badge>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </DashboardLayout>
  );
}
