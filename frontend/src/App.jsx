import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./context/AuthContext";
import LandingPage from "./pages/LandingPage";
import OnboardingPage from "./pages/OnboardingPage";
import DashboardPage from "./pages/DashboardPage";
import CarbonAssessmentPage from "./pages/CarbonAssessmentPage";
import RecommendationsPage from "./pages/RecommendationsPage";
import CarpoolPage from "./pages/CarpoolPage";
import CampaignsPage from "./pages/CampaignsPage";
import LeaderboardPage from "./pages/LeaderboardPage";
import ImpactAnalyticsPage from "./pages/ImpactAnalyticsPage";
import AdminDashboardPage from "./pages/AdminDashboardPage";

function ProtectedRoute({ children }) {
  const { user, activeCommunity, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#f3f6f4] text-sm font-semibold text-brand-800">
        Loading GreenCircle...
      </div>
    );
  }
  if (!user) return <Navigate to="/onboarding" replace />;
  if (!activeCommunity) return <Navigate to="/onboarding" replace />;
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/onboarding" element={<OnboardingPage />} />
      <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
      <Route path="/carbon" element={<ProtectedRoute><CarbonAssessmentPage /></ProtectedRoute>} />
      <Route path="/recommendations" element={<ProtectedRoute><RecommendationsPage /></ProtectedRoute>} />
      <Route path="/carpool" element={<ProtectedRoute><CarpoolPage /></ProtectedRoute>} />
      <Route path="/campaigns" element={<ProtectedRoute><CampaignsPage /></ProtectedRoute>} />
      <Route path="/leaderboard" element={<ProtectedRoute><LeaderboardPage /></ProtectedRoute>} />
      <Route path="/impact" element={<ProtectedRoute><ImpactAnalyticsPage /></ProtectedRoute>} />
      <Route path="/admin" element={<ProtectedRoute><AdminDashboardPage /></ProtectedRoute>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
