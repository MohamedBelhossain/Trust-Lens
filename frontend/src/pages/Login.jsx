import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ArrowRight, ScanEye } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import api, { getApiError } from "../services/api.js";
import { ErrorBanner, Field, SubmitButton } from "../components/ui.jsx";
import TrustlensScene from "../components/TrustlensScene.jsx";

export default function Login() {
  const { login } = useAuth();
  const location = useLocation();
  const [username, setUsername] = useState(location.state?.email || "");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [needsVerification, setNeedsVerification] = useState(false);
  const [resent, setResent] = useState("");

  async function submit(event) {
    event.preventDefault(); setLoading(true); setError(""); setNeedsVerification(false); setResent("");
    try { await login({ username, password }); }
    catch (reason) {
      const body = reason?.response?.data;
      if (body?.code === "email_not_verified") {
        setNeedsVerification(true);
        setError(body.error || "Confirm your email address before signing in.");
      } else {
        setError(getApiError(reason));
      }
    }
    finally { setLoading(false); }
  }

  async function resend() {
    setResent("");
    try {
      const { data } = await api.post("/auth/resend-verification/", { identifier: username });
      setResent(data.detail || "A new activation link is on its way.");
    } catch { setResent("The link could not be requested. Try again in a moment."); }
  }

  return <AuthShell title="Welcome back" subtitle="Sign in to run a check and see your reports">
    {location.state?.verified && <div className="mb-4 rounded-xl border border-teal-300/20 bg-teal-300/[.06] px-3 py-2.5 text-[11px] leading-5 text-teal-100">Email confirmed. Sign in and the check you started opens straight away.</div>}
    <ErrorBanner>{error}</ErrorBanner>
    {needsVerification && <div className="mt-3 flex flex-wrap items-center gap-2 rounded-xl border border-amber-300/20 bg-amber-300/[.06] px-3 py-2.5 text-[11px] text-amber-100"><span className="flex-1">Not activated yet? Send the link again.</span><button type="button" onClick={resend} className="rounded-lg border border-amber-300/30 px-2.5 py-1 font-medium text-amber-100 transition hover:bg-amber-300/10">Resend link</button></div>}
    {resent && <p className="mt-2 text-[11px] text-slate-400">{resent}</p>}
    <form onSubmit={submit} className="mt-6 space-y-4">
      <Field label="Email or username" autoComplete="username" required value={username} onChange={(event) => setUsername(event.target.value)} placeholder="you@example.com" />
      <Field label="Password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Enter your password" />
      <SubmitButton loading={loading} className="mt-2 w-full">Sign in <ArrowRight size={16} /></SubmitButton>
    </form>
    <p className="mt-6 text-center text-sm text-slate-400">New to TRUSTLENS? <Link className="font-medium text-[#f49a66] hover:text-[#ffb17e]" to="/register">Create an account</Link></p>
  </AuthShell>;
}

export function AuthShell({ title, subtitle, children }) {
  return <div className="relative isolate grid min-h-screen place-items-center overflow-hidden bg-[#05080d] px-4 py-10 text-slate-200">
    <TrustlensScene />
    <div className="pointer-events-none absolute inset-0 bg-[linear-gradient(180deg,rgba(5,8,13,.45),rgba(5,8,13,.82))]" />
    <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,rgba(19,39,61,.18),#05080d_78%)]" />
    <div className="relative z-10 w-full max-w-md">
      <Link to="/login" className="mb-7 flex items-center justify-center gap-3"><div className="grid size-11 place-items-center rounded-full border border-white/15 bg-white/[.06] text-white"><ScanEye size={21} /></div><span className="text-[13px] font-semibold tracking-[.25em] text-slate-100">TRUSTLENS</span></Link>
      <div className="auth-card rounded-[24px] p-6 sm:p-8"><div className="text-center"><div className="mb-2 text-[9px] font-semibold uppercase tracking-[.22em] text-[#f49a66]">See the signals</div><h1 className="text-2xl font-medium tracking-tight text-slate-100">{title}</h1><p className="mt-2 text-sm text-slate-400">{subtitle}</p></div>{children}</div>
      <p className="mt-5 text-center text-[10px] uppercase tracking-[.18em] text-slate-500">Look closer before you pay</p>
    </div>
  </div>;
}
