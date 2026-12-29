import React from "react";

const TONES = {
  green: "bg-emerald-50 text-emerald-800 border-emerald-200",
  amber: "bg-amber-50 text-amber-800 border-amber-200",
  red: "bg-rose-50 text-rose-800 border-rose-200",
  blue: "bg-sky-50 text-sky-800 border-sky-200",
  slate: "bg-slate-100 text-slate-700 border-slate-200",
  purple: "bg-violet-50 text-violet-800 border-violet-200",
};

export function Badge({ children, tone = "slate", className = "" }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
        TONES[tone] || TONES.slate
      } ${className}`}
    >
      {children}
    </span>
  );
}

export const CATEGORY_COLORS = {
  TRANSPORT: "#059669",
  ELECTRICITY: "#d97706",
  WASTE: "#7c3aed",
  WATER: "#0284c7",
};

export function formatKg(val) {
  const n = Number(val || 0);
  if (Math.abs(n) >= 1000) return `${(n / 1000).toFixed(2)} t`;
  return `${n.toFixed(1)} kg`;
}
