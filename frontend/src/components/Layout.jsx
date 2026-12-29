import React, { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  BarChart3,
  Building2,
  Calendar,
  Car,
  ChevronDown,
  Gauge,
  GraduationCap,
  Leaf,
  LayoutDashboard,
  LogOut,
  Menu,
  ShieldCheck,
  Sparkles,
  Trophy,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { Badge } from "./Badge";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/carbon", label: "Carbon Assessment", icon: Gauge },
  { to: "/recommendations", label: "AI Recommendations", icon: Sparkles },
  { to: "/carpool", label: "Smart Carpool", icon: Car },
  { to: "/campaigns", label: "Campaigns", icon: Calendar },
  { to: "/leaderboard", label: "Leaderboard & Rewards", icon: Trophy },
  { to: "/impact", label: "Impact Analytics", icon: BarChart3 },
  { to: "/admin", label: "Admin Console", icon: ShieldCheck, adminOnly: true },
];

export function DashboardLayout({ title, subtitle, children, headerRight }) {
  const { user, communities, activeCommunity, selectCommunity, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navigate = useNavigate();

  const isAdmin = activeCommunity?.member_role === "ADMIN";

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  const sidebarContent = (
    <div className="flex h-full flex-col bg-[#0c241b] text-emerald-50">
      {/* Brand */}
      <div className="flex items-center justify-between px-5 py-5 border-b border-white/10">
        <button
          onClick={() => navigate("/dashboard")}
          className="flex items-center gap-2.5 text-left"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-500 text-white shadow-lg shadow-brand-950/40">
            <Leaf className="h-5 w-5" />
          </div>
          <div>
            <div className="text-base font-bold tracking-tight text-white">GreenCircle</div>
            <div className="text-[11px] text-emerald-300/80">Measure → Reduce</div>
          </div>
        </button>
        <button
          className="lg:hidden rounded-lg p-1 text-emerald-200 hover:bg-white/10"
          onClick={() => setSidebarOpen(false)}
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      {/* Community Switcher */}
      <div className="px-4 py-4 border-b border-white/10">
        <label className="text-[10px] font-semibold uppercase tracking-wider text-emerald-300/70">
          Active Community
        </label>
        <div className="relative mt-1.5">
          <select
            value={activeCommunity?.id || ""}
            onChange={(e) => {
              const found = communities.find((c) => c.id === e.target.value);
              if (found) selectCommunity(found);
            }}
            className="w-full appearance-none rounded-xl bg-white/10 border border-white/10 px-3 py-2 pr-8 text-xs font-semibold text-white focus:outline-none focus:ring-2 focus:ring-brand-400"
          >
            {communities.map((c) => (
              <option key={c.id} value={c.id} className="text-slate-900">
                {c.name} ({c.community_type})
              </option>
            ))}
          </select>
          <ChevronDown className="pointer-events-none absolute right-2.5 top-2.5 h-4 w-4 text-emerald-200" />
        </div>
        {activeCommunity && (
          <div className="mt-2 flex flex-wrap items-center gap-1.5">
            <span className="inline-flex items-center gap-1 rounded-full bg-brand-500/20 px-2 py-0.5 text-[10px] font-semibold text-emerald-200">
              {activeCommunity.community_type === "COLLEGE" ? (
                <GraduationCap className="h-3 w-3" />
              ) : (
                <Building2 className="h-3 w-3" />
              )}
              {activeCommunity.community_type}
            </span>
            <span className="inline-flex items-center rounded-full bg-white/10 px-2 py-0.5 text-[10px] font-semibold text-white">
              {activeCommunity.member_role}
            </span>
            <span className="inline-flex items-center rounded-full bg-amber-400/20 px-2 py-0.5 text-[10px] font-semibold text-amber-200">
              {activeCommunity.eco_points ?? 0} pts
            </span>
          </div>
        )}
        <button
          onClick={() => navigate("/onboarding")}
          className="mt-2.5 w-full rounded-lg border border-white/15 py-1.5 text-[11px] font-medium text-emerald-100 hover:bg-white/10 transition"
        >
          + Create or Join Community
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {NAV_ITEMS.filter((i) => !i.adminOnly || isAdmin).map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                isActive
                  ? "bg-brand-500 text-white shadow-sm"
                  : "text-emerald-100/80 hover:bg-white/10 hover:text-white"
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      {/* User footer */}
      <div className="border-t border-white/10 p-4">
        <div className="flex items-center justify-between gap-2">
          <div className="min-w-0">
            <div className="truncate text-sm font-semibold text-white">{user?.name}</div>
            <div className="truncate text-[11px] text-emerald-200/70">{user?.email}</div>
          </div>
          <button
            onClick={handleLogout}
            title="Sign out"
            className="rounded-lg p-2 text-emerald-200 hover:bg-white/10 hover:text-white transition"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#f3f6f4]">
      {/* Desktop sidebar */}
      <aside className="hidden lg:block lg:w-64 lg:shrink-0 lg:sticky lg:top-0 lg:h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/50" onClick={() => setSidebarOpen(false)} />
          <aside className="relative w-72 max-w-[85vw] h-full">{sidebarContent}</aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <button
                onClick={() => setSidebarOpen(true)}
                className="lg:hidden rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h1 className="text-lg sm:text-xl font-bold text-slate-900 truncate">{title}</h1>
                  {activeCommunity?.is_demo_data && (
                    <Badge tone="amber">Simulated Pilot Data</Badge>
                  )}
                </div>
                {subtitle && <p className="text-xs sm:text-sm text-slate-500 truncate">{subtitle}</p>}
              </div>
            </div>
            <div className="flex items-center gap-2">{headerRight}</div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-6">
          {children}
        </main>
      </div>
    </div>
  );
}
