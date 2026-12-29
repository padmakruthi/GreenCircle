import React, { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Building2, GraduationCap, KeyRound, Leaf, LogIn, PlusCircle, UserPlus } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";
import { Badge } from "../components/Badge";

export default function OnboardingPage() {
  const [params] = useSearchParams();
  const initialMode = params.get("mode") === "register" ? "register" : "login";
  const { user, communities, login, register, selectCommunity, refreshCommunityState, logout } = useAuth();
  const navigate = useNavigate();

  const [authTab, setAuthTab] = useState(initialMode);
  const [email, setEmail] = useState("admin@greencircle.edu");
  const [password, setPassword] = useState("GreenCircle123!");
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // Community create/join
  const [commTab, setCommTab] = useState("join");
  const [inviteCode, setInviteCode] = useState("GIT-CAMPUS");
  const [consentRide, setConsentRide] = useState(true);
  const [commName, setCommName] = useState("");
  const [commType, setCommType] = useState("COLLEGE");
  const [commLocation, setCommLocation] = useState("");
  const [commDesc, setCommDesc] = useState("");

  const handleAuth = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (authTab === "login") {
        const res = await login(email, password);
        if (res.communities.length > 0) {
          navigate("/dashboard");
        }
      } else {
        await register(name, email, password);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const quickLogin = async (demoEmail) => {
    setError("");
    setBusy(true);
    try {
      const res = await login(demoEmail, "GreenCircle123!");
      if (res.communities.length > 0) navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleJoin = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const joined = await api.joinCommunity({
        invite_code: inviteCode,
        consent_ride_sharing: consentRide,
      });
      await refreshCommunityState(joined.id);
      selectCommunity(joined);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const created = await api.createCommunity({
        name: commName,
        community_type: commType,
        location: commLocation,
        description: commDesc,
      });
      await refreshCommunityState(created.id);
      selectCommunity(created);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#f3f6f4] flex flex-col justify-center py-10 px-4">
      <div className="mx-auto w-full max-w-5xl">
        <div className="flex items-center justify-between mb-6">
          <button onClick={() => navigate("/")} className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-700 text-white">
              <Leaf className="h-5 w-5" />
            </div>
            <div className="text-left">
              <div className="text-lg font-extrabold text-slate-900">GreenCircle</div>
              <div className="text-xs text-slate-500">Community Onboarding</div>
            </div>
          </button>
          {user && (
            <div className="flex items-center gap-3">
              <span className="text-xs text-slate-600">Signed in as <strong>{user.name}</strong></span>
              <button onClick={logout} className="text-xs font-semibold text-rose-600 hover:underline">
                Sign out
              </button>
            </div>
          )}
        </div>

        {error && (
          <div className="mb-5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            {error}
          </div>
        )}

        <div className="grid lg:grid-cols-2 gap-6">
          {/* Step 1: Account Login / Register */}
          <div className="gc-card p-6 sm:p-8">
            <h2 className="text-xl font-bold text-slate-900">
              {user ? "Your Joined Communities" : authTab === "login" ? "Sign in to GreenCircle" : "Create your account"}
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              {user
                ? "Switch directly to a pilot community or create/join another on the right."
                : "Access either a College Campus or Residential Colony with the same account."}
            </p>

            {!user ? (
              <>
                <div className="mt-5 grid grid-cols-2 rounded-xl bg-slate-100 p-1">
                  <button
                    onClick={() => setAuthTab("login")}
                    className={`rounded-lg py-2 text-xs font-semibold transition ${
                      authTab === "login" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
                    }`}
                  >
                    <LogIn className="inline h-3.5 w-3.5 mr-1" /> Sign In
                  </button>
                  <button
                    onClick={() => setAuthTab("register")}
                    className={`rounded-lg py-2 text-xs font-semibold transition ${
                      authTab === "register" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
                    }`}
                  >
                    <UserPlus className="inline h-3.5 w-3.5 mr-1" /> Register
                  </button>
                </div>

                <form onSubmit={handleAuth} className="mt-5 space-y-4">
                  {authTab === "register" && (
                    <div>
                      <label className="text-xs font-semibold text-slate-700">Full Name</label>
                      <input
                        className="gc-input mt-1"
                        required
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        placeholder="e.g., Kavya Menon"
                      />
                    </div>
                  )}
                  <div>
                    <label className="text-xs font-semibold text-slate-700">Email Address</label>
                    <input
                      className="gc-input mt-1"
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="you@example.com"
                    />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-700">Password</label>
                    <input
                      className="gc-input mt-1"
                      type="password"
                      required
                      minLength={6}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                  </div>
                  <button disabled={busy} className="gc-btn-primary w-full">
                    {busy ? "Please wait..." : authTab === "login" ? "Sign In" : "Create Account"}
                  </button>
                </form>

                <div className="mt-6 border-t border-slate-100 pt-4">
                  <div className="text-xs font-semibold text-slate-500 mb-2">
                    Quick Demo Pilot Sign-in (Password: <code>GreenCircle123!</code>)
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => quickLogin("admin@greencircle.edu")}
                      className="gc-btn-secondary !py-1.5 !px-3 !text-xs"
                    >
                      Admin (Campus + Colony)
                    </button>
                    <button
                      type="button"
                      onClick={() => quickLogin("aarav@greencircle.edu")}
                      className="gc-btn-secondary !py-1.5 !px-3 !text-xs"
                    >
                      Student (Aarav)
                    </button>
                    <button
                      type="button"
                      onClick={() => quickLogin("meera@greencircle.edu")}
                      className="gc-btn-secondary !py-1.5 !px-3 !text-xs"
                    >
                      Resident (Meera)
                    </button>
                  </div>
                </div>
              </>
            ) : (
              <div className="mt-5 space-y-3">
                {communities.length === 0 && (
                  <div className="rounded-xl bg-amber-50 border border-amber-200 p-4 text-sm text-amber-800">
                    You haven&apos;t joined a community yet. Use invite code <strong>GIT-CAMPUS</strong> (college)
                    or <strong>SUNRISE-RES</strong> (residential) on the right, or create a new community.
                  </div>
                )}
                {communities.map((c) => (
                  <button
                    key={c.id}
                    onClick={() => {
                      selectCommunity(c);
                      navigate("/dashboard");
                    }}
                    className="w-full text-left rounded-xl border border-slate-200 p-4 hover:border-brand-400 hover:bg-brand-50/30 transition"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="font-bold text-slate-900">{c.name}</div>
                      <Badge tone="green">{c.community_type}</Badge>
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      {c.location} · Role: <strong>{c.member_role}</strong> · Code: <code>{c.invite_code}</code>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Step 2: Create or Join Community */}
          <div className="gc-card p-6 sm:p-8">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-bold text-slate-900">Create or Join Community</h2>
              <Badge tone="blue">Unified Platform</Badge>
            </div>
            <p className="mt-1 text-sm text-slate-500">
              College administrators and apartment committees use the exact same workflow.
            </p>

            <div className="mt-5 grid grid-cols-2 rounded-xl bg-slate-100 p-1">
              <button
                onClick={() => setCommTab("join")}
                className={`rounded-lg py-2 text-xs font-semibold transition ${
                  commTab === "join" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
                }`}
              >
                <KeyRound className="inline h-3.5 w-3.5 mr-1" /> Join via Code
              </button>
              <button
                onClick={() => setCommTab("create")}
                className={`rounded-lg py-2 text-xs font-semibold transition ${
                  commTab === "create" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
                }`}
              >
                <PlusCircle className="inline h-3.5 w-3.5 mr-1" /> Create New
              </button>
            </div>

            {!user && (
              <div className="mt-4 rounded-xl bg-slate-50 border border-slate-200 px-3.5 py-2.5 text-xs text-slate-600">
                Sign in or register on the left first to join or create a community.
              </div>
            )}

            {commTab === "join" ? (
              <form onSubmit={handleJoin} className="mt-5 space-y-4">
                <div>
                  <label className="text-xs font-semibold text-slate-700">Community Invite Code</label>
                  <input
                    className="gc-input mt-1 uppercase tracking-wider font-mono"
                    required
                    value={inviteCode}
                    onChange={(e) => setInviteCode(e.target.value)}
                    placeholder="GIT-CAMPUS or SUNRISE-RES"
                  />
                  <div className="mt-1.5 flex gap-2 text-[11px] text-slate-500">
                    <button
                      type="button"
                      className="underline hover:text-brand-700"
                      onClick={() => setInviteCode("GIT-CAMPUS")}
                    >
                      Use College Demo (GIT-CAMPUS)
                    </button>
                    <span>·</span>
                    <button
                      type="button"
                      className="underline hover:text-brand-700"
                      onClick={() => setInviteCode("SUNRISE-RES")}
                    >
                      Use Colony Demo (SUNRISE-RES)
                    </button>
                  </div>
                </div>
                <label className="flex items-start gap-2.5 rounded-xl bg-slate-50 p-3 border border-slate-200/80 text-xs text-slate-600">
                  <input
                    type="checkbox"
                    checked={consentRide}
                    onChange={(e) => setConsentRide(e.target.checked)}
                    className="mt-0.5 rounded border-slate-300 text-brand-700"
                  />
                  <span>
                    I consent to sharing hub/neighborhood-level commute routes (never exact home
                    addresses) with verified members of this community for carpool matching.
                  </span>
                </label>
                <button disabled={!user || busy} className="gc-btn-primary w-full">
                  Join Community
                </button>
              </form>
            ) : (
              <form onSubmit={handleCreate} className="mt-5 space-y-4">
                <div>
                  <label className="text-xs font-semibold text-slate-700">Community Type</label>
                  <div className="mt-1.5 grid grid-cols-2 gap-3">
                    {[
                      { id: "COLLEGE", label: "College Campus", icon: GraduationCap },
                      { id: "RESIDENTIAL", label: "Residential Colony", icon: Building2 },
                    ].map(({ id, label, icon: Icon }) => (
                      <button
                        type="button"
                        key={id}
                        onClick={() => setCommType(id)}
                        className={`flex items-center justify-center gap-2 rounded-xl border p-3 text-xs font-semibold transition ${
                          commType === id
                            ? "border-brand-600 bg-brand-50 text-brand-800"
                            : "border-slate-200 text-slate-600 hover:bg-slate-50"
                        }`}
                      >
                        <Icon className="h-4 w-4" /> {label}
                      </button>
                    ))}
                  </div>
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-700">Community Name</label>
                  <input
                    className="gc-input mt-1"
                    required
                    value={commName}
                    onChange={(e) => setCommName(e.target.value)}
                    placeholder="e.g., Oakwood Engineering College"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-700">Location / City</label>
                  <input
                    className="gc-input mt-1"
                    required
                    value={commLocation}
                    onChange={(e) => setCommLocation(e.target.value)}
                    placeholder="e.g., Bengaluru"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-700">Description</label>
                  <textarea
                    className="gc-input mt-1"
                    rows={2}
                    value={commDesc}
                    onChange={(e) => setCommDesc(e.target.value)}
                    placeholder="Brief description of your sustainability goal..."
                  />
                </div>
                <button disabled={!user || busy} className="gc-btn-primary w-full">
                  Create Community as Admin
                </button>
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
