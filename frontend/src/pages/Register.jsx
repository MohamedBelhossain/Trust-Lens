import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, MailCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import api, { getApiError } from "../services/api.js";
import { AuthShell } from "./Login.jsx";
import Turnstile from "../components/Turnstile.jsx";
import { ErrorBanner, Field, SubmitButton } from "../components/ui.jsx";
import { peekPendingLink } from "../services/pendingLink.js";

export default function Register() {
  const { register } = useAuth();
  const [form, setForm] = useState({ email: "", password: "" });
  const [config, setConfig] = useState({ turnstile_site_key: "", turnstile_enabled: true, email_sender: "" });
  const [token, setToken] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);
  const [created, setCreated] = useState(null);
  const pendingLink = peekPendingLink();
  const update = (field) => (event) => setForm((state) => ({ ...state, [field]: event.target.value }));

  useEffect(() => {
    api.get("/auth/config/")
      .then(({ data }) => setConfig(data))
      .catch(() => setError("The sign-up configuration could not be loaded. Reload the page."));
  }, []);

  async function submit(event) {
    event.preventDefault();
    setError("");
    if (config.turnstile_enabled && !token) {
      setError("Complete the human verification check first.");
      return;
    }
    setLoading(true);
    try {
      const data = await register({ ...form, turnstile_token: token });
      setCreated(data);
    } catch (reason) {
      setError(getApiError(reason));
      if (window.turnstile) window.turnstile.reset();
      setToken("");
    } finally { setLoading(false); }
  }

  async function resend() {
    setNotice("");
    try {
      const { data } = await api.post("/auth/resend-verification/", { identifier: form.email });
      setNotice(data.detail || "A new activation link is on its way.");
    } catch {
      setNotice("The link could not be requested. Try again in a moment.");
    }
  }

  if (created) {
    return <AuthShell title="Check your email" subtitle="One step left before the check can run">
      <div className="mt-6 flex flex-col items-center gap-3 text-center">
        <MailCheck size={30} className="text-teal-300" />
        <p className="text-sm leading-6 text-slate-300">
          We sent an activation link to <span className="font-medium text-slate-100">{form.email}</span>.
        </p>
        {config.email_sender && <p className="text-[11px] text-slate-500">Sender: {config.email_sender}</p>}
        <p className="text-[11px] leading-5 text-slate-500">Open the link to confirm the address. It is valid for 3 days; check the spam folder before asking for another one.</p>
        {pendingLink && <p className="text-[11px] leading-5 text-teal-200/80">We kept the link you pasted, so the check starts as soon as you sign in.</p>}
        <button type="button" onClick={resend} className="mt-1 inline-flex min-h-10 items-center justify-center rounded-xl border border-white/15 px-4 text-xs font-medium text-slate-200 transition hover:border-white/30 hover:text-white">Resend the activation link</button>
        {notice && <p className="text-[11px] text-slate-400">{notice}</p>}
        <Link to="/login" className="text-xs text-slate-400 underline-offset-4 hover:text-white hover:underline">I have already confirmed my email</Link>
      </div>
    </AuthShell>;
  }

  return <AuthShell title="Create your account" subtitle="An email address, a password, and a quick check that you are a person.">
    <ErrorBanner>{error}</ErrorBanner>
    <form onSubmit={submit} className="mt-6 space-y-4">
      <Field label="Email address" type="email" autoComplete="email" required value={form.email} onChange={update("email")} placeholder="you@example.com" />
      <Field label="Password" type="password" autoComplete="new-password" minLength="8" required value={form.password} onChange={update("password")} placeholder="At least 8 characters" />
      {config.turnstile_enabled && <Turnstile siteKey={config.turnstile_site_key} onToken={setToken} onError={setError} />}
      <SubmitButton loading={loading} className="mt-2 w-full" disabled={config.turnstile_enabled && !token}>Create account <ArrowRight size={16} /></SubmitButton>
      {config.turnstile_enabled && !token && <p className="text-center text-[11px] text-slate-500">The button unlocks when the human verification check finishes.</p>}
      <p className="text-center text-[10px] leading-5 text-slate-500">Protected by Cloudflare Turnstile. We confirm the address belongs to you before the account can sign in.</p>
    </form>
    <p className="mt-6 text-center text-sm text-slate-400">Already registered? <Link className="font-medium text-[#f49a66] hover:text-[#ffb17e]" to="/login">Sign in</Link></p>
  </AuthShell>;
}
