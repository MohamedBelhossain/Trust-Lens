import { lazy, Suspense } from "react";
import { Navigate, Outlet, Route, Routes } from "react-router-dom";
import { useAuth } from "./context/AuthContext.jsx";
import Navbar from "./components/Navbar.jsx";
import { PageLoader } from "./components/ui.jsx";

const Home = lazy(() => import("./pages/Home.jsx"));
const Analysis = lazy(() => import("./pages/Analysis.jsx"));
const Results = lazy(() => import("./pages/Results.jsx"));
const History = lazy(() => import("./pages/History.jsx"));
const Seller = lazy(() => import("./pages/Seller.jsx"));
const UrlAnalysis = lazy(() => import("./pages/UrlAnalysis.jsx"));
const Login = lazy(() => import("./pages/Login.jsx"));
const Register = lazy(() => import("./pages/Register.jsx"));

function ProtectedLayout() {
  const { user, loading } = useAuth();
  if (loading) return <PageLoader label="Restoring your session" />;
  if (!user) return <Navigate to="/login" replace />;
  return (
    <div className="min-h-screen bg-[#07111f] text-slate-100">
      <Navbar />
      <main className="mx-auto w-full max-w-[1440px] px-4 pb-14 pt-7 sm:px-6 lg:px-10 lg:pt-10">
        <Outlet />
      </main>
    </div>
  );
}

function GuestRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <PageLoader label="Restoring your session" />;
  return user ? <Navigate to="/" replace /> : children;
}

export default function App() {
  return (
    <Suspense fallback={<PageLoader label="Loading TRUSTLENS" />}>
      <Routes>
        <Route path="/login" element={<GuestRoute><Login /></GuestRoute>} />
        <Route path="/register" element={<GuestRoute><Register /></GuestRoute>} />
        <Route element={<ProtectedLayout />}>
          <Route index element={<Home />} />
          <Route path="/analyze" element={<Analysis />} />
          <Route path="/analysis/:id" element={<Results />} />
          <Route path="/history" element={<History />} />
          <Route path="/seller" element={<Seller />} />
          <Route path="/url" element={<UrlAnalysis />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}
