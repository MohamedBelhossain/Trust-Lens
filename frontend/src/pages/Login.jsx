import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import api, { getApiError } from "../services/api.js";
import { ErrorBanner, Field, SubmitButton } from "../components/ui.jsx";
import { Wordmark } from "../components/Navbar.jsx";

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

  return (
    <AuthShell title="Welcome back" subtitle="Sign in to run a check and see your reports">
      {location.state?.verified && (
        <div className="mb-5 rounded-[10px] border border-[color-mix(in_srgb,var(--color-low)_22%,transparent)] bg-[var(--color-low-soft)] px-3.5 py-3 text-[0.875rem] leading-6 text-[var(--color-low)]">
          Email confirmed. Sign in and the check you started opens straight away.
        </div>
      )}
      <ErrorBanner>{error}</ErrorBanner>
      {needsVerification && (
        <div className="mt-3 flex flex-wrap items-center gap-2 rounded-[10px] border border-[var(--color-line)] bg-[var(--color-paper)] px-3.5 py-3 text-[0.875rem]">
          <span className="flex-1">Not activated yet? Send the link again.</span>
          <button type="button" onClick={resend} className="btn btn-secondary btn-sm !min-h-9">Resend link</button>
        </div>
      )}
      {resent && <p className="micro mt-2">{resent}</p>}

      <form onSubmit={submit} className="mt-7 space-y-5">
        <Field label="Email or username" autoComplete="username" required value={username} onChange={(event) => setUsername(event.target.value)} placeholder="you@example.com" />
        <Field label="Password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Enter your password" />
        <SubmitButton loading={loading} className="!mt-7 w-full">Sign in <ArrowRight size={16} strokeWidth={1.8} /></SubmitButton>
      </form>

      <p className="mt-7 text-center text-[0.9375rem] text-[var(--color-ink-mute)]">
        New to TRUSTLENS? <Link className="link" to="/register">Create an account</Link>
      </p>
    </AuthShell>
  );
}

export function AuthShell({ title, subtitle, children }) {
  return (
    <div className="flex min-h-screen flex-col bg-[var(--color-paper)]">
      <header className="page flex h-20 items-center justify-between">
        <Link to="/" className="flex min-h-11 items-center rounded-md"><Wordmark /></Link>
        <Link to="/" className="btn btn-ghost btn-sm !min-h-11">Back to site</Link>
      </header>

      <main className="flex flex-1 items-start justify-center px-5 pb-16 pt-4 sm:items-center sm:pt-0">
        <div className="rise w-full max-w-[26rem]">
          <div className="mb-7">
            <h1 className="h1 !text-[2rem]">{title}</h1>
            <p className="small mt-2">{subtitle}</p>
          </div>
          <div className="card p-6 sm:p-7">{children}</div>
          <p className="mt-6 text-center text-[0.75rem] uppercase tracking-[0.16em] text-[var(--color-ink-faint)]">
            Look closer before you pay
          </p>
        </div>
      </main>
    </div>
  );
}
