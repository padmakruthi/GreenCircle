import React, { useEffect, useState } from "react";
import { MapContainer, Marker, Polyline, Popup, TileLayer } from "react-leaflet";
import L from "leaflet";
import { CheckCircle2, Clock, MapPin, Plus, Search, ShieldCheck, Users } from "lucide-react";
import { DashboardLayout } from "../components/Layout";
import { Badge, formatKg } from "../components/Badge";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

// Fix Leaflet default marker icons in Vite bundles
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
});

// Hyderabad hub-level coordinates only (privacy-safe: never exposes exact home addresses)
const HUB_PRESETS = [
  { label: "Dundigal Hub (Current Location)", lat: 17.5546, lng: 78.4193 },
  { label: "Hitech City Metro Hub", lat: 17.4435, lng: 78.3870 },
  { label: "KPHB Metro Hub", lat: 17.4933, lng: 78.3996 },
  { label: "Mehdipatnam Pillar Hub", lat: 17.3951, lng: 78.4310 },
  { label: "Ameerpet Metro Hub", lat: 17.4375, lng: 78.4482 },
  { label: "Secunderabad Jn Hub", lat: 17.4399, lng: 78.4983 },
  { label: "Sunrise Colony Gate, Kondapur", lat: 17.4685, lng: 78.3585 },
  { label: "Gachibowli Campus Gate", lat: 17.4401, lng: 78.3489 },
];

export default function CarpoolPage() {
  const { user, activeCommunity, refreshCommunityState } = useAuth();
  const [rides, setRides] = useState([]);
  const [matches, setMatches] = useState(null);
  const [originFilter, setOriginFilter] = useState("");
  const [destFilter, setDestFilter] = useState("Campus");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [showOffer, setShowOffer] = useState(false);

  // Offer ride form state
  const [originHub, setOriginHub] = useState(HUB_PRESETS[0].label);
  const [destHub, setDestHub] = useState(HUB_PRESETS[5].label);
  const [departure, setDeparture] = useState(
    new Date(Date.now() + 24 * 3600 * 1000).toISOString().slice(0, 16)
  );
  const [seats, setSeats] = useState(2);
  const [vehicleType, setVehicleType] = useState("Petrol Car");
  const [distanceKm, setDistanceKm] = useState(8.5);
  const [recurring, setRecurring] = useState(true);

  const loadRides = async () => {
    if (!activeCommunity) return;
    const data = await api.listRides(activeCommunity.id);
    setRides(data);
  };

  useEffect(() => {
    setMatches(null);
    loadRides().catch((e) => setError(e.message));
  }, [activeCommunity]);

  const handleFindMatches = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const originObj = HUB_PRESETS.find((h) => h.label.toLowerCase().includes(originFilter.toLowerCase()) && originFilter);
      const data = await api.matchRides({
        community_id: activeCommunity.id,
        origin: originFilter,
        destination: destFilter,
        origin_lat: originObj?.lat,
        origin_lng: originObj?.lng,
      });
      setMatches(data);
      setMsg(`Smart Commute Matching scored ${data.length} compatible open ride(s).`);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleOfferRide = async (e) => {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      const oPreset = HUB_PRESETS.find((h) => h.label === originHub);
      const dPreset = HUB_PRESETS.find((h) => h.label === destHub);
      await api.offerRide({
        community_id: activeCommunity.id,
        origin: originHub,
        origin_lat: oPreset?.lat ?? 12.9784,
        origin_lng: oPreset?.lng ?? 77.6408,
        destination: destHub,
        dest_lat: dPreset?.lat ?? 12.9716,
        dest_lng: dPreset?.lng ?? 77.5946,
        departure_time: new Date(departure).toISOString(),
        available_seats: Number(seats),
        vehicle_type: vehicleType,
        distance_km: Number(distanceKm),
        is_recurring: recurring,
      });
      setMsg("Ride offered! Neighborhood/hub-level location only is visible to verified members.");
      setShowOffer(false);
      await loadRides();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRequestSeat = async (ride) => {
    setError("");
    setMsg("");
    try {
      await api.requestSeat(ride.id, { pickup_hub: ride.origin });
      setMsg("Seat requested! Waiting for driver approval.");
      await loadRides();
      if (matches) setMatches(null);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRespondRequest = async (reqId, status) => {
    setError("");
    try {
      await api.respondRideRequest(reqId, status);
      setMsg(`Seat request ${status.toLowerCase()}.`);
      await loadRides();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleTwoWayConfirm = async (rideId) => {
    setError("");
    setMsg("");
    try {
      const res = await api.confirmRideTwoWay(rideId);
      if (res.status === "TWO_WAY_VERIFIED") {
        setMsg(
          `Two-way confirmation complete! Both sides verified → ${res.avoided_co2_kg} kg CO₂e avoided and eco points awarded.`
        );
        await refreshCommunityState();
      } else {
        setMsg(
          "Your side is confirmed! Points & avoided CO₂e will unlock automatically once the other party confirms."
        );
      }
      await loadRides();
    } catch (err) {
      setError(err.message);
    }
  };

  const displayRides = matches ?? rides;
  const mapCenter =
    displayRides.find((r) => r.origin_lat && r.origin_lng)
      ? [
          displayRides.find((r) => r.origin_lat).origin_lat,
          displayRides.find((r) => r.origin_lng).origin_lng,
        ]
      : [12.9716, 77.5946];

  return (
    <DashboardLayout
      title="Smart Carpool"
      subtitle="Hub-level matching scored by starting distance & time · Two-way ride confirmation before points"
      headerRight={
        <button onClick={() => setShowOffer((s) => !s)} className="gc-btn-primary !py-2 !text-xs">
          <Plus className="h-4 w-4" /> {showOffer ? "Close Form" : "Offer a Ride"}
        </button>
      }
    >
      {msg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {msg}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* Privacy & Two-Way Confirmation Callout */}
      <div className="rounded-2xl border border-brand-200 bg-brand-50/70 px-4 py-3 flex flex-wrap items-center justify-between gap-2 text-xs text-brand-900">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-brand-700 shrink-0" />
          <span>
            <strong>Privacy-First & Two-Way Verified:</strong> Only hub/neighborhood landmarks are shown (never home addresses).
            Driver <strong>and</strong> rider must both confirm a completed trip before points & avoided CO₂e are credited.
          </span>
        </div>
      </div>

      {/* Offer Ride Form */}
      {showOffer && (
        <form onSubmit={handleOfferRide} className="gc-card p-6 grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div className="sm:col-span-2 lg:col-span-3">
            <h2 className="text-base font-bold text-slate-900">Offer a Shared Commute</h2>
          </div>
          <div>
            <label className="text-xs font-semibold text-slate-700">Origin Hub</label>
            <select className="gc-input mt-1" value={originHub} onChange={(e) => setOriginHub(e.target.value)}>
              {HUB_PRESETS.map((h) => (
                <option key={h.label} value={h.label}>{h.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold text-slate-700">Destination Hub</label>
            <select className="gc-input mt-1" value={destHub} onChange={(e) => setDestHub(e.target.value)}>
              {HUB_PRESETS.map((h) => (
                <option key={h.label} value={h.label}>{h.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold text-slate-700">Departure Time</label>
            <input className="gc-input mt-1" type="datetime-local" required value={departure} onChange={(e) => setDeparture(e.target.value)} />
          </div>
          <div>
            <label className="text-xs font-semibold text-slate-700">Available Seats</label>
            <input className="gc-input mt-1" type="number" min="1" max="6" required value={seats} onChange={(e) => setSeats(e.target.value)} />
          </div>
          <div>
            <label className="text-xs font-semibold text-slate-700">Vehicle Type</label>
            <select className="gc-input mt-1" value={vehicleType} onChange={(e) => setVehicleType(e.target.value)}>
              <option>Petrol Car</option>
              <option>Diesel Car</option>
              <option>EV Car</option>
              <option>Two-Wheeler</option>
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold text-slate-700">Est. Route Distance (km)</label>
            <input className="gc-input mt-1" type="number" step="0.1" min="0.5" required value={distanceKm} onChange={(e) => setDistanceKm(e.target.value)} />
          </div>
          <label className="flex items-center gap-2 text-xs text-slate-600 sm:col-span-2">
            <input type="checkbox" checked={recurring} onChange={(e) => setRecurring(e.target.checked)} />
            Recurring weekday commute (gives higher match score)
          </label>
          <div className="flex justify-end">
            <button className="gc-btn-primary w-full sm:w-auto">Publish Ride Offer</button>
          </div>
        </form>
      )}

      {/* Map + Smart Match Finder */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 gc-card p-3">
          <div className="h-[340px] w-full overflow-hidden rounded-xl">
            <MapContainer center={mapCenter} zoom={12} style={{ height: "100%", width: "100%" }}>
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {displayRides
                .filter((r) => r.origin_lat && r.dest_lat)
                .map((r) => (
                  <React.Fragment key={r.id}>
                    <Polyline
                      positions={[
                        [r.origin_lat, r.origin_lng],
                        [r.dest_lat, r.dest_lng],
                      ]}
                      pathOptions={{ color: r.status === "COMPLETED" ? "#0284c7" : "#059669", weight: 4 }}
                    />
                    <Marker position={[r.origin_lat, r.origin_lng]}>
                      <Popup>
                        <div className="text-xs">
                          <strong>{r.origin}</strong> → {r.destination}
                          <br />
                          Driver: {r.driver_name} · {r.available_seats} seat(s) left
                        </div>
                      </Popup>
                    </Marker>
                  </React.Fragment>
                ))}
            </MapContainer>
          </div>
          <div className="mt-2 px-2 flex items-center justify-between text-[11px] text-slate-500">
            <span>Leaflet + OpenStreetMap · Green = Open Route · Blue = Two-Way Verified Trip</span>
            <span>Hub-level privacy</span>
          </div>
        </div>

        <div className="lg:col-span-5 gc-card p-6 flex flex-col justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-900">Smart Commute Matcher</h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Scores open rides by hub distance (40), destination match (30), departure window (20), and recurring route/seats (10).
            </p>
            <form onSubmit={handleFindMatches} className="mt-4 space-y-3">
              <div>
                <label className="text-xs font-semibold text-slate-700">Starting Hub Keyword</label>
                <input
                  className="gc-input mt-1"
                  value={originFilter}
                  onChange={(e) => setOriginFilter(e.target.value)}
                  placeholder="e.g., Indiranagar, Koramangala, Jayanagar"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-700">Destination Keyword</label>
                <input
                  className="gc-input mt-1"
                  value={destFilter}
                  onChange={(e) => setDestFilter(e.target.value)}
                  placeholder="e.g., Campus or Metro"
                />
              </div>
              <div className="flex gap-2">
                <button className="gc-btn-primary flex-1">
                  <Search className="h-4 w-4" /> Find Compatible Rides
                </button>
                {matches && (
                  <button
                    type="button"
                    onClick={() => setMatches(null)}
                    className="gc-btn-secondary"
                  >
                    Show All
                  </button>
                )}
              </div>
            </form>
          </div>
          <div className="mt-4 rounded-xl bg-slate-50 border border-slate-200/70 p-3 text-xs text-slate-600">
            <strong>Tip for Demo:</strong> Try logging in as <code>aarav@greencircle.edu</code> and
            confirming the <strong>Jayanagar → Campus</strong> EV ride that Dr. Ananya already confirmed
            from the driver side—watch points & avoided CO₂e unlock immediately!
          </div>
        </div>
      </div>

      {/* Rides List */}
      <div className="grid md:grid-cols-2 gap-5">
        {displayRides.map((r) => {
          const isDriver = r.driver_id === user?.id;
          const myReq = r.requests?.find((rq) => rq.passenger_id === user?.id);
          const canConfirm =
            !r.points_awarded &&
            ((isDriver && !r.driver_confirmed) ||
              (myReq && myReq.status === "ACCEPTED" && !myReq.passenger_confirmed));

          return (
            <div key={r.id} className="gc-card p-5 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge tone={r.status === "COMPLETED" ? "blue" : r.status === "OPEN" ? "green" : "amber"}>
                      {r.status}
                    </Badge>
                    {r.is_recurring && <Badge tone="purple">Recurring</Badge>}
                    {r.points_awarded && <Badge tone="green">Two-Way Verified</Badge>}
                  </div>
                  <div className="mt-2 flex items-center gap-1.5 text-sm font-bold text-slate-900">
                    <MapPin className="h-4 w-4 text-brand-600 shrink-0" />
                    <span>{r.origin} → {r.destination}</span>
                  </div>
                </div>
                {r.match_score != null && (
                  <div className="rounded-xl bg-brand-50 border border-brand-200 px-2.5 py-1.5 text-center shrink-0">
                    <div className="text-[10px] font-bold text-brand-700 uppercase">Match</div>
                    <div className="text-lg font-extrabold text-brand-800 leading-none">{r.match_score}%</div>
                  </div>
                )}
              </div>

              <div className="grid grid-cols-3 gap-2 text-xs text-slate-600">
                <div className="flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5" />
                  {new Date(r.departure_time).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })}
                </div>
                <div className="flex items-center gap-1">
                  <Users className="h-3.5 w-3.5" />
                  {r.available_seats}/{r.total_seats} seats open
                </div>
                <div className="text-right font-semibold text-slate-800">
                  {r.distance_km} km · {r.vehicle_type}
                </div>
              </div>

              {r.match_reasons?.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {r.match_reasons.map((reason) => (
                    <span key={reason} className="rounded-md bg-emerald-50 text-emerald-800 px-2 py-0.5 text-[11px]">
                      {reason}
                    </span>
                  ))}
                </div>
              )}

              {/* Two-Way Confirmation Status Strip */}
              <div className="rounded-xl bg-slate-50 border border-slate-200/70 p-3 text-xs flex flex-wrap items-center justify-between gap-2">
                <div className="space-y-0.5">
                  <div className="font-semibold text-slate-700">
                    Driver: {r.driver_name}{" "}
                    <span className={r.driver_confirmed ? "text-emerald-700" : "text-slate-400"}>
                      ({r.driver_confirmed ? "Confirmed ✓" : "Pending"})
                    </span>
                  </div>
                  <div className="text-slate-500">
                    Accepted riders: {r.requests?.filter((x) => x.status === "ACCEPTED").length || 0} ·
                    Confirmed: {r.requests?.filter((x) => x.passenger_confirmed).length || 0}
                  </div>
                </div>
                {r.points_awarded ? (
                  <span className="font-bold text-emerald-700">
                    {formatKg(r.avoided_co2_kg)} CO₂e avoided
                  </span>
                ) : null}
              </div>

              {/* Pending seat requests visible to driver */}
              {isDriver && r.requests?.filter((rq) => rq.status === "PENDING").length > 0 && (
                <div className="space-y-2 border-t border-slate-100 pt-2">
                  <div className="text-[11px] font-bold text-slate-500 uppercase">Seat Requests</div>
                  {r.requests
                    .filter((rq) => rq.status === "PENDING")
                    .map((rq) => (
                      <div key={rq.id} className="flex items-center justify-between gap-2 text-xs">
                        <span>{rq.passenger_name} ({rq.pickup_hub})</span>
                        <div className="flex gap-1.5">
                          <button
                            onClick={() => handleRespondRequest(rq.id, "ACCEPTED")}
                            className="rounded-lg bg-brand-700 text-white px-2.5 py-1 text-[11px] font-semibold"
                          >
                            Accept
                          </button>
                          <button
                            onClick={() => handleRespondRequest(rq.id, "REJECTED")}
                            className="rounded-lg border border-slate-200 px-2.5 py-1 text-[11px] font-semibold text-slate-600"
                          >
                            Reject
                          </button>
                        </div>
                      </div>
                    ))}
                </div>
              )}

              {/* Actions */}
              <div className="flex flex-wrap items-center justify-end gap-2 pt-1">
                {!isDriver && !myReq && r.status === "OPEN" && r.available_seats > 0 && (
                  <button onClick={() => handleRequestSeat(r)} className="gc-btn-primary !py-1.5 !px-3 !text-xs">
                    Request Seat
                  </button>
                )}
                {myReq && !r.points_awarded && (
                  <Badge tone={myReq.status === "ACCEPTED" ? "green" : "amber"}>
                    My Request: {myReq.status}
                  </Badge>
                )}
                {canConfirm && (
                  <button
                    onClick={() => handleTwoWayConfirm(r.id)}
                    className="gc-btn-secondary !border-brand-400 !text-brand-800 !bg-brand-50 !py-1.5 !px-3 !text-xs"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Confirm Completed Trip
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </DashboardLayout>
  );
}
