import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, MailCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import api, { getApiError } from "../services/api.js";
import { AuthShell } from "./Login.jsx";
import Turnstile from "../components/Turnstile.jsx";
import { ErrorBanner, Field, SubmitButton } from "../components/ui.jsx";

export default function Register() {
  const { register } = useAuth();
  const [form, setForm] = useState({ username: "", email: "", password: "" });
  const [config, setConfig] = useState({ turnstile_site_key: "", turnstile_enabled: true });
  const [token, setToken] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [created, setCreated] = useState(null);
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

  if (created) {
    return <AuthShell title="Check your email" subtitle="One step left before you can sign in">
      <div className="mt-6 flex flex-col items-center gap-3 text-center">
        <MailCheck size={30} className="text-teal-300" />
        <p className="text-sm leading-6 text-slate-300">
          We sent an activation link to <span className="font-medium text-slate-100">{form.email}</span>. Open it to confirm the address, then sign in.
        </p>
        <p className="text-[11px] leading-5 text-slate-500">The link is valid for 3 days. Check the spam folder before asking for another one.</p>
        <Link to="/login" className="mt-2 inline-flex min-h-11 items-center justify-center rounded-xl bg-[#f49a66] px-5 text-sm font-semibold text-[#21130e] transition hover:bg-[#ffb17e]">Go to sign in</Link>
      </div>
    </AuthShell>;
  }

  return <AuthShell title="Create your workspace" subtitle="Set up a protected analyst account">
    <ErrorBanner>{error}</ErrorBanner>
    <form onSubmit={submit} className="mt-6 space-y-4">
      <Field label="Username" autoComplete="username" minLength="3" required value={form.username} onChange={update("username")} placeholder="Choose a username" />
      <Field label="Email address" type="email" autoComplete="email" required value={form.email} onChange={update("email")} placeholder="analyst@company.com" />
      <Field label="Password" type="password" autoComplete="new-password" minLength="8" required value={form.password} onChange={update("password")} placeholder="At least 8 characters" />
      {config.turnstile_enabled && <Turnstile siteKey={config.turnstile_site_key} onToken={setToken} onError={setError} />}
      <SubmitButton loading={loading} className="mt-2 w-full" disabled={config.turnstile_enabled && !token}>Create account <ArrowRight size={16} /></SubmitButton>
      <p className="text-center text-[10px] leading-5 text-slate-500">Protected by Cloudflare Turnstile. The activation email confirms the address belongs to you.</p>
    </form>
    <p className="mt-6 text-center text-sm text-slate-400">Already registered? <Link className="font-medium text-[#f49a66] hover:text-[#ffb17e]" to="/login">Sign in</Link></p>
  </AuthShell>;
}
