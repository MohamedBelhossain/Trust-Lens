import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, ShieldCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import { getApiError } from "../services/api.js";
import { ErrorBanner, Field, SubmitButton } from "../components/ui.jsx";

export default function Login() {
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event) {
    event.preventDefault(); setLoading(true); setError("");
    try { await login({ username, password }); }
    catch (reason) { setError(getApiError(reason)); }
    finally { setLoading(false); }
  }

  return <AuthShell title="Welcome back" subtitle="Sign in to your trust and safety workspace">
    <ErrorBanner>{error}</ErrorBanner>
    <form onSubmit={submit} className="mt-6 space-y-4">
      <Field label="Username" autoComplete="username" required value={username} onChange={(event) => setUsername(event.target.value)} placeholder="Your username" />
      <Field label="Password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Enter your password" />
      <SubmitButton loading={loading} className="mt-2 w-full">Sign in <ArrowRight size={16} /></SubmitButton>
    </form>
    <p className="mt-6 text-center text-sm text-slate-500">New to TRUSTLENS? <Link className="font-medium text-teal-200 hover:text-teal-100" to="/register">Create an account</Link></p>
  </AuthShell>;
}

export function AuthShell({ title, subtitle, children }) {
  return <div className="relative grid min-h-screen place-items-center overflow-hidden bg-[#07111f] px-4 py-10 text-slate-100">
    <div className="grid-glow pointer-events-none absolute inset-x-0 top-0 h-96" />
    <div className="relative w-full max-w-md">
      <Link to="/login" className="mb-7 flex items-center justify-center gap-3"><div className="grid size-11 place-items-center rounded-xl bg-teal-300 text-slate-950"><ShieldCheck size={23} /></div><span className="text-sm font-bold tracking-[.25em] text-white">TRUSTLENS</span></Link>
      <div className="panel p-6 sm:p-8"><div className="text-center"><h1 className="text-2xl font-semibold text-white">{title}</h1><p className="mt-2 text-sm text-slate-400">{subtitle}</p></div>{children}</div>
      <p className="mt-5 text-center text-[11px] text-slate-600">Listing intelligence for informed review</p>
    </div>
  </div>;
}
