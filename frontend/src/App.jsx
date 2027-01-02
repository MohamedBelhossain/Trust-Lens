import { lazy, Suspense } from "react";
import { Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./context/AuthContext.jsx";
import Navbar from "./components/Navbar.jsx";
import { PageLoader } from "./components/ui.jsx";

const Landing = lazy(() => import("./pages/Landing.jsx"));
const Home = lazy(() => import("./pages/Home.jsx"));
const Analysis = lazy(() => import("./pages/Analysis.jsx"));
const Results = lazy(() => import("./pages/Results.jsx"));
const History = lazy(() => import("./pages/History.jsx"));
const Login = lazy(() => import("./pages/Login.jsx"));
const Register = lazy(() => import("./pages/Register.jsx"));
const Verify = lazy(() => import("./pages/Verify.jsx"));
const Profile = lazy(() => import("./pages/Profile.jsx"));
const Admin = lazy(() => import("./pages/Admin.jsx"));

function ProtectedLayout() {
  const { user, loading } = useAuth();
  const { pathname } = useLocation();
  if (loading) return <PageLoader label="Restoring your session" />;
  if (!user) return <Navigate to="/login" replace />;
  const isHome = pathname === "/dashboard";
  return (
    <div className="relative min-h-screen bg-[#05080d] text-slate-200">
      <Navbar />
      <main className={isHome ? "w-full" : "workspace-main mx-auto w-full max-w-[1440px] px-4 pb-14 pt-7 sm:px-6 lg:px-10 lg:pt-10"}>
        <Outlet />
      </main>
    </div>
  );
}

function GuestRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <PageLoader label="Restoring your session" />;
  return user ? <Navigate to="/dashboard" replace /> : children;
}

/** The public landing page; a signed-in visitor goes straight to their workspace. */
function LandingRoute() {
  const { user, loading } = useAuth();
  if (loading) return <PageLoader label="Loading TRUSTLENS" />;
  return user ? <Navigate to="/dashboard" replace /> : <Landing />;
}

function StaffRoute({ children }) {
  const { user } = useAuth();
  return user?.is_staff ? children : <Navigate to="/dashboard" replace />;
}

export default function App() {
  return (
    <Suspense fallback={<PageLoader label="Loading TRUSTLENS" />}>
      <Routes>
        <Route path="/" element={<LandingRoute />} />
        <Route path="/login" element={<GuestRoute><Login /></GuestRoute>} />
        <Route path="/register" element={<GuestRoute><Register /></GuestRoute>} />
        <Route path="/verify/:token" element={<Verify />} />
        <Route element={<ProtectedLayout />}>
          <Route path="/dashboard" element={<Home />} />
          <Route path="/analyze" element={<Analysis />} />
          <Route path="/analysis/:id" element={<Results />} />
          <Route path="/history" element={<History />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="/admin" element={<StaffRoute><Admin /></StaffRoute>} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}
