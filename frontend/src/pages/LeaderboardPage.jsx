import React, { useEffect, useState } from "react";
import { Award, CheckCircle2, Gift, Trophy } from "lucide-react";
import { DashboardLayout } from "../components/Layout";
import { Badge, formatKg } from "../components/Badge";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

export default function LeaderboardPage() {
  const { activeCommunity, refreshCommunityState } = useAuth();
  const [rows, setRows] = useState([]);
  const [rewards, setRewards] = useState([]);
  const [redemptions, setRedemptions] = useState([]);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    if (!activeCommunity) return;
    const [lb, rw, rd] = await Promise.all([
      api.leaderboard(activeCommunity.id),
      api.listRewards(activeCommunity.id),
      api.listRedemptions(activeCommunity.id),
    ]);
    setRows(lb.members || []);
    setRewards(rw);
    setRedemptions(rd);
  };

  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, [activeCommunity]);

  const handleRedeem = async (coupon) => {
    setError("");
    setMsg("");
    try {
      const res = await api.redeemReward(coupon.id);
      setMsg(`Redeemed "${res.coupon_title}"! Voucher code: ${res.voucher_code}`);
      await Promise.all([load(), refreshCommunityState()]);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <DashboardLayout
      title="Leaderboard & Rewards"
      subtitle="Ranks members by verified eco points earned from confirmed actions, rides & events"
      headerRight={
        <div className="rounded-xl bg-amber-50 border border-amber-200 px-3.5 py-2 text-xs font-bold text-amber-800">
          My Balance: {activeCommunity?.eco_points ?? 0} Verified Pts
        </div>
      }
    >
      {msg && <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{msg}</div>}
      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}

      {/* Leaderboard Table */}
      <div className="gc-card p-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Trophy className="h-5 w-5 text-amber-500" />
            <h2 className="text-base font-bold text-slate-900">Community Rankings (Verified Points)</h2>
          </div>
          <Badge tone="green">Anti-Gaming: Verified Only</Badge>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="py-2.5 px-3">Rank</th>
                <th className="py-2.5 px-3">Member</th>
                <th className="py-2.5 px-3 text-right">Verified Pts</th>
                <th className="py-2.5 px-3 text-center">Actions Verified</th>
                <th className="py-2.5 px-3 text-center">Events Attended</th>
                <th className="py-2.5 px-3 text-center">Verified Rides</th>
                <th className="py-2.5 px-3 text-right">Est. Avoided</th>
                <th className="py-2.5 px-3 text-right">Rewards Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((r) => (
                <tr key={r.user_id} className="hover:bg-slate-50/70">
                  <td className="py-3 px-3 font-extrabold text-slate-900">
                    {r.rank <= 3 ? <Award className="inline h-4 w-4 text-amber-500 mr-1" /> : null}#{r.rank}
                  </td>
                  <td className="py-3 px-3">
                    <div className="font-bold text-slate-900">{r.name}</div>
                    <div className="text-[11px] text-slate-500">{r.role}</div>
                  </td>
                  <td className="py-3 px-3 text-right font-extrabold text-brand-700 text-sm">{r.verified_points}</td>
                  <td className="py-3 px-3 text-center">{r.verified_actions}</td>
                  <td className="py-3 px-3 text-center">{r.events_attended}</td>
                  <td className="py-3 px-3 text-center">{r.verified_rides_hosted}</td>
                  <td className="py-3 px-3 text-right font-semibold text-emerald-700">{formatKg(r.estimated_avoided_kg)}</td>
                  <td className="py-3 px-3 text-right">
                    <Badge tone={r.rewards_eligible ? "green" : "slate"}>
                      {r.rewards_eligible ? "Coupon Eligible" : "In Progress"}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Supporting Feature: Reward Coupons */}
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Gift className="h-5 w-5 text-amber-600" />
            <h2 className="text-lg font-bold text-slate-900">Reward Coupons</h2>
            <Badge tone="amber">Supporting Engagement Feature</Badge>
          </div>
          <span className="text-xs text-slate-500">Unlocked strictly by verified climate action points</span>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {rewards.map((c) => {
            const canAfford = (activeCommunity?.eco_points ?? 0) >= c.points_cost && c.stock > 0;
            return (
              <div key={c.id} className="gc-card p-5 flex flex-col justify-between gap-4">
                <div>
                  <div className="flex items-center justify-between">
                    <Badge tone="green">{c.discount_label}</Badge>
                    <span className="text-xs font-bold text-amber-700">{c.points_cost} pts</span>
                  </div>
                  <h3 className="mt-2.5 text-sm font-bold text-slate-900">{c.title}</h3>
                  <div className="text-xs font-medium text-slate-500">{c.partner}</div>
                  <p className="mt-1.5 text-xs text-slate-600">{c.description}</p>
                </div>
                <div className="flex items-center justify-between pt-2 border-t border-slate-100">
                  <span className="text-[11px] text-slate-500">{c.stock} left</span>
                  <button
                    disabled={!canAfford}
                    onClick={() => handleRedeem(c)}
                    className="gc-btn-primary !py-1.5 !px-3 !text-xs"
                  >
                    {canAfford ? "Redeem Coupon" : `Need ${c.points_cost} pts`}
                  </button>
                </div>
              </div>
            );
          })}
        </div>

        {redemptions.length > 0 && (
          <div className="gc-card p-5">
            <h3 className="text-sm font-bold text-slate-900 mb-3 flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" /> My Redeemed Vouchers
            </h3>
            <div className="grid sm:grid-cols-2 gap-3">
              {redemptions.map((rd) => (
                <div key={rd.id} className="rounded-xl bg-emerald-50 border border-emerald-200 p-3 text-xs flex items-center justify-between">
                  <div>
                    <div className="font-bold text-emerald-900">{rd.coupon_title} ({rd.discount_label})</div>
                    <div className="text-emerald-700">{rd.partner} · -{rd.points_spent} pts</div>
                  </div>
                  <code className="rounded-lg bg-white px-2.5 py-1 font-bold text-emerald-900 border border-emerald-200">
                    {rd.voucher_code}
                  </code>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
