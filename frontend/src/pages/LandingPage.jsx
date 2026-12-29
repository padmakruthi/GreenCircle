import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  Building2,
  Car,
  CheckCircle2,
  CloudRain,
  Gift,
  GraduationCap,
  Leaf,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingDown,
} from "lucide-react";

const STORY_STEPS = [
  { num: "01", title: "Measure", desc: "Log transport, electricity, water & waste with documented emission factors.", icon: Target },
  { num: "02", title: "Identify", desc: "Pinpoint community-level emission hotspots against a clear baseline.", icon: BarChart3 },
  { num: "03", title: "Recommend", desc: "Hybrid AI ranks interventions via S = 0.4I + 0.3F + 0.2P + 0.1C.", icon: Sparkles },
  { num: "04", title: "Act", desc: "Coordinate smart carpooling, power-down drives & No-Vehicle Days.", icon: Car },
  { num: "05", title: "Verify", desc: "Two-way ride confirmation & admin checks lock integrity before points.", icon: ShieldCheck },
  { num: "06", title: "Reduce", desc: "Compare baseline vs post-action CO₂e transparently.", icon: TrendingDown },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#f4f7f5] text-slate-900">
      {/* Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-200/70 bg-white/85 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-700 text-white shadow-sm">
              <Leaf className="h-5 w-5" />
            </div>
            <div>
              <div className="text-lg font-extrabold tracking-tight text-slate-900">GreenCircle</div>
              <div className="text-[11px] font-medium text-brand-700">Community Carbon Action Platform</div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Link to="/onboarding" className="text-sm font-semibold text-slate-700 hover:text-brand-700">
              Sign in
            </Link>
            <Link to="/onboarding?mode=register" className="gc-btn-primary">
              Get Started <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden bg-[#0a231a] text-white">
        <div className="absolute inset-0 opacity-20 bg-[radial-gradient(circle_at_top_right,#34d399,transparent_45%),radial-gradient(circle_at_bottom_left,#059669,transparent_40%)]" />
        <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-16 lg:py-24">
          <div className="grid lg:grid-cols-12 gap-12 items-center">
            <div className="lg:col-span-7 space-y-6">
              <span className="inline-flex items-center gap-2 rounded-full bg-brand-500/20 border border-brand-400/30 px-3.5 py-1 text-xs font-semibold text-emerald-200">
                <Leaf className="h-3.5 w-3.5" /> One platform. Multiple communities. Measurable climate action.
              </span>
              <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight leading-[1.08]">
                Measure carbon.{" "}
                <span className="text-emerald-400">Coordinate action.</span>{" "}
                Verify the drop.
              </h1>
              <p className="text-base sm:text-lg text-emerald-100/85 max-w-2xl leading-relaxed">
                GreenCircle doesn&apos;t stop at telling a community how much carbon it emits. It identifies
                emission hotspots, recommends practical AI-assisted interventions, coordinates carpooling
                and campaigns, and transparently tracks avoided CO₂e against the baseline.
              </p>
              <div className="flex flex-wrap gap-3 pt-2">
                <Link
                  to="/onboarding"
                  className="inline-flex items-center gap-2 rounded-xl bg-emerald-400 px-6 py-3 text-sm font-bold text-[#052016] hover:bg-emerald-300 transition"
                >
                  Explore Live Pilot <ArrowRight className="h-4 w-4" />
                </Link>
                <a
                  href="#workflow"
                  className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/5 px-6 py-3 text-sm font-semibold text-white hover:bg-white/10 transition"
                >
                  How It Works
                </a>
              </div>
              <div className="flex flex-wrap gap-x-6 gap-y-2 pt-3 text-xs text-emerald-200/90">
                <span className="inline-flex items-center gap-1.5">
                  <GraduationCap className="h-4 w-4 text-emerald-400" /> Primary Pilot: College Campus
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Building2 className="h-4 w-4 text-emerald-400" /> Secondary Pilot: Residential Colony
                </span>
              </div>
            </div>

            {/* Key Message Card */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-white/15 bg-white/10 backdrop-blur-md p-6 space-y-5 shadow-2xl">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-emerald-300">
                    Core Innovation Loop
                  </span>
                  <span className="rounded-full bg-emerald-400/20 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-200">
                    Modular Monolith
                  </span>
                </div>
                <div className="space-y-3">
                  {[
                    ["Transport Hotspot Detected", "55%+ share in Campus Pilot"],
                    ["Hybrid AI Prioritization", "Launch 7-Day Smart Carpool Challenge"],
                    ["Two-Way Trip Confirmation", "Driver + Rider confirm before points"],
                    ["Transparent CO₂e Accounting", "Factor snapshots never silently rewritten"],
                  ].map(([title, sub]) => (
                    <div
                      key={title}
                      className="flex items-start gap-3 rounded-xl bg-white/5 border border-white/10 p-3.5"
                    >
                      <CheckCircle2 className="h-5 w-5 text-emerald-400 shrink-0 mt-0.5" />
                      <div>
                        <div className="text-sm font-semibold text-white">{title}</div>
                        <div className="text-xs text-emerald-100/75">{sub}</div>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="rounded-xl bg-black/25 p-3.5 text-xs text-emerald-100/85 border border-white/10">
                  <strong className="text-emerald-300">Demo Credentials:</strong>{" "}
                  <code>admin@greencircle.edu</code> or <code>aarav@greencircle.edu</code> /{" "}
                  <code>GreenCircle123!</code>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Core 6-Step Workflow */}
      <section id="workflow" className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-16">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <span className="text-xs font-bold uppercase tracking-wider text-brand-700">Central Story</span>
          <h2 className="mt-2 text-3xl font-extrabold text-slate-900">
            Measure → Identify → Recommend → Act → Verify → Reduce
          </h2>
          <p className="mt-3 text-sm text-slate-600">
            Carbon-footprint measurement and verified reduction sit at the core of GreenCircle—built for
            both college campuses and residential colonies using a single shared codebase.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {STORY_STEPS.map(({ num, title, desc, icon: Icon }) => (
            <div key={num} className="gc-card p-6 hover:border-brand-300 transition">
              <div className="flex items-center justify-between mb-4">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-700">
                  <Icon className="h-5 w-5" />
                </div>
                <span className="text-xs font-extrabold text-slate-300">{num}</span>
              </div>
              <h3 className="text-lg font-bold text-slate-900">{title}</h3>
              <p className="mt-1.5 text-sm text-slate-600 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Supporting Roadmap Features (Explicitly separated!) */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 pb-20">
        <div className="rounded-3xl border border-slate-200 bg-white p-6 sm:p-10">
          <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
            <div>
              <span className="inline-flex items-center rounded-full bg-amber-50 border border-amber-200 px-3 py-1 text-xs font-semibold text-amber-800">
                Supporting Features — Not the Primary Innovation
              </span>
              <h3 className="mt-2 text-2xl font-bold text-slate-900">
                Resilience & Engagement Extensions
              </h3>
            </div>
            <Link to="/onboarding" className="gc-btn-secondary">
              Launch Prototype <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="grid md:grid-cols-3 gap-5">
            <div className="rounded-2xl bg-slate-50 p-5 border border-slate-200/70">
              <CloudRain className="h-6 w-6 text-sky-600 mb-3" />
              <div className="text-sm font-bold text-slate-900">Heat & Heavy-Rain Alerts</div>
              <p className="mt-1 text-xs text-slate-600 leading-relaxed">
                Weather-based commute advisories help members adapt travel plans safely (currently using a
                clearly labeled simulated advisory demo feed).
              </p>
            </div>
            <div className="rounded-2xl bg-slate-50 p-5 border border-slate-200/70">
              <Gift className="h-6 w-6 text-amber-600 mb-3" />
              <div className="text-sm font-bold text-slate-900">Reward Coupons</div>
              <p className="mt-1 text-xs text-slate-600 leading-relaxed">
                Verified eco points from leaderboard-ranked actions, events, and confirmed carpools unlock
                community partner discounts.
              </p>
            </div>
            <div className="rounded-2xl bg-slate-50 p-5 border border-slate-200/70">
              <Sparkles className="h-6 w-6 text-emerald-600 mb-3" />
              <div className="text-sm font-bold text-slate-900">Future Impact Estimator</div>
              <p className="mt-1 text-xs text-slate-600 leading-relaxed">
                Transparent what-if scenario calculator showing possible CO₂e savings if suggestions are
                adopted—no unsupported ML claims.
              </p>
            </div>
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-200 bg-white py-6 text-center text-xs text-slate-500">
        GreenCircle Prototype · Modular Monolith (React + FastAPI + SQLAlchemy / PostgreSQL) · Awareness becomes action. Action becomes measurable impact.
      </footer>
    </div>
  );
}
