const API_BASE = import.meta.env.VITE_API_URL || "/api/v1";

function getToken() {
  return localStorage.getItem("gc_token");
}

export async function apiRequest(path, options = {}) {
  const token = getToken();
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && path !== "/auth/login") {
    localStorage.removeItem("gc_token");
  }

  let data = null;
  const text = await res.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!res.ok) {
    const err = new Error(data?.detail || `Request failed (${res.status})`);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  // Auth
  register: (body) => apiRequest("/auth/register", { method: "POST", body: JSON.stringify(body) }),
  login: (body) => apiRequest("/auth/login", { method: "POST", body: JSON.stringify(body) }),
  me: () => apiRequest("/auth/me"),

  // Communities
  listCommunities: () => apiRequest("/communities"),
  createCommunity: (body) => apiRequest("/communities", { method: "POST", body: JSON.stringify(body) }),
  joinCommunity: (body) => apiRequest("/communities/join", { method: "POST", body: JSON.stringify(body) }),
  getCommunity: (id) => apiRequest(`/communities/${id}`),
  listMembers: (id) => apiRequest(`/communities/${id}/members`),
  updateMember: (cid, mid, body) =>
    apiRequest(`/communities/${cid}/members/${mid}`, { method: "PATCH", body: JSON.stringify(body) }),

  // Carbon
  listFactors: () => apiRequest("/carbon-factors"),
  submitActivity: (body) => apiRequest("/activities", { method: "POST", body: JSON.stringify(body) }),
  listMyActivities: (cid) => apiRequest(`/activities${cid ? `?community_id=${cid}` : ""}`),
  listCommunityActivities: (cid) => apiRequest(`/communities/${cid}/activities`),
  carbonSummary: (cid) => apiRequest(`/communities/${cid}/carbon-summary`),
  emissionHotspots: (cid) => apiRequest(`/communities/${cid}/emission-hotspots`),
  carbonHistory: (cid) => apiRequest(`/communities/${cid}/carbon-history`),

  // Recommendations & Actions
  generateRecommendations: (cid) =>
    apiRequest(`/communities/${cid}/recommendations/generate`, { method: "POST" }),
  listRecommendations: (cid) => apiRequest(`/communities/${cid}/recommendations`),
  updateRecommendationStatus: (id, status) =>
    apiRequest(`/recommendations/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) }),
  startAction: (recId, evidence_note = "") =>
    apiRequest(`/recommendations/${recId}/actions`, {
      method: "POST",
      body: JSON.stringify({ evidence_note }),
    }),
  listActions: (cid) => apiRequest(`/communities/${cid}/actions`),
  completeAction: (id, evidence_note = "") =>
    apiRequest(`/actions/${id}/complete`, { method: "PATCH", body: JSON.stringify({ evidence_note }) }),
  verifyAction: (id, body = {}) =>
    apiRequest(`/actions/${id}/verify`, { method: "PATCH", body: JSON.stringify(body) }),

  // Carpool
  offerRide: (body) => apiRequest("/rides", { method: "POST", body: JSON.stringify(body) }),
  listRides: (cid) => apiRequest(`/rides?community_id=${cid}`),
  matchRides: (params) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")
    ).toString();
    return apiRequest(`/rides/matches?${qs}`);
  },
  requestSeat: (rideId, body = {}) =>
    apiRequest(`/rides/${rideId}/requests`, { method: "POST", body: JSON.stringify(body) }),
  respondRideRequest: (reqId, status) =>
    apiRequest(`/ride-requests/${reqId}`, { method: "PATCH", body: JSON.stringify({ status }) }),
  confirmRideTwoWay: (rideId) => apiRequest(`/rides/${rideId}/confirm`, { method: "PATCH" }),

  // Events & Leaderboard
  createEvent: (body) => apiRequest("/events", { method: "POST", body: JSON.stringify(body) }),
  listEvents: (cid) => apiRequest(`/events?community_id=${cid}`),
  registerEvent: (id) => apiRequest(`/events/${id}/register`, { method: "POST" }),
  recordAttendance: (id, user_id = null) =>
    apiRequest(`/events/${id}/attendance`, {
      method: "POST",
      body: JSON.stringify({ user_id }),
    }),
  leaderboard: (cid) => apiRequest(`/communities/${cid}/leaderboard`),

  // Impact & Scenario
  impact: (cid) => apiRequest(`/communities/${cid}/impact`),
  monthlyImpact: (cid) => apiRequest(`/communities/${cid}/impact/monthly`),
  impactReport: (cid) => apiRequest(`/communities/${cid}/impact/report`),
  impactScenario: (cid, params) => {
    const qs = new URLSearchParams(params).toString();
    return apiRequest(`/communities/${cid}/impact/scenario?${qs}`);
  },

  // Supporting Features: Rewards & Weather Alerts
  listRewards: (cid) => apiRequest(`/communities/${cid}/rewards`),
  redeemReward: (id) => apiRequest(`/rewards/${id}/redeem`, { method: "POST" }),
  listRedemptions: (cid) => apiRequest(`/communities/${cid}/redemptions`),
  listWeatherAlerts: (cid) => apiRequest(`/communities/${cid}/weather-alerts`),
  createWeatherAlert: (cid, body) =>
    apiRequest(`/communities/${cid}/weather-alerts`, { method: "POST", body: JSON.stringify(body) }),
  toggleWeatherAlert: (id) => apiRequest(`/weather-alerts/${id}/toggle`, { method: "PATCH" }),
};
