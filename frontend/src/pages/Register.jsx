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
  const [form, setForm] = useState({ username: "", email: "", password: "", password_confirm: "" });
  const [config, setConfig] = useState({ turnstile_site_key: "", turnstile_enabled: true, email_sender: "" });
  const [token, setToken] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);
  const [created, setCreated] = useState(null);
  const pendingLink = peekPendingLink();
  const update = (field) => (event) => setForm((state) => ({ ...state, [field]: event.target.value }));
  const passwordsDiffer = Boolean(form.password_confirm) && form.password !== form.password_confirm;

  useEffect(() => {
    api.get("/auth/config/")
      .then(({ data }) => setConfig(data))
      .catch(() => setError("The sign-up configuration could not be loaded. Reload the page."));
  }, []);

  async function submit(event) {
    event.preventDefault();
    setError("");
    if (form.password !== form.password_confirm) {
      setError("The two passwords do not match.");
      return;
    }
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
    return (
      <AuthShell title="Check your email" subtitle="One step left before you can sign in">
        <div className="flex flex-col items-start gap-4">
          <span className="grid size-11 place-items-center rounded-full border border-[var(--color-line)] bg-[var(--color-paper)]">
            <MailCheck size={20} strokeWidth={1.7} className="text-[var(--color-low)]" />
          </span>
          <p className="body-text">
            We sent an activation link to <span className="font-medium text-[var(--color-ink)]">{form.email}</span>. Your
            account stays inactive until you open it.
          </p>
          {config.email_sender && <p className="micro">Sender: {config.email_sender}</p>}
          <p className="micro">
            Open the link to activate the account, then sign in. It is valid for 3 days; check the spam folder before
            asking for another one.
          </p>
          {pendingLink && (
            <p className="micro rounded-[10px] border border-[var(--color-line)] bg-[var(--color-paper)] px-3.5 py-3">
              We kept the link you pasted, so the check starts as soon as you sign in.
            </p>
          )}
          <button type="button" onClick={resend} className="btn btn-secondary btn-sm mt-1">
            Resend the activation link
          </button>
          {notice && <p className="micro">{notice}</p>}
          <Link to="/login" className="link text-[0.9375rem]">
            I have already activated my account
          </Link>
        </div>
      </AuthShell>
    );
  }

  return (
    <AuthShell
      title="Create your account"
      subtitle="A username, an email address, a password, and a quick check that you are a person."
    >
      <ErrorBanner>{error}</ErrorBanner>
      <form onSubmit={submit} className="mt-6 space-y-5">
        <Field
          label="Username"
          autoComplete="username"
          required
          minLength={3}
          maxLength={30}
          pattern="[A-Za-z0-9._\-]{3,30}"
          title="3 to 30 characters: letters, numbers, dots, dashes or underscores."
          value={form.username}
          onChange={update("username")}
          placeholder="mohamed_b"
          hint="This is the name shown on your account."
        />
        <Field label="Email address" type="email" autoComplete="email" required value={form.email} onChange={update("email")} placeholder="you@example.com" />
        <Field label="Password" type="password" autoComplete="new-password" minLength="8" required value={form.password} onChange={update("password")} placeholder="At least 8 characters" />
        <Field
          label="Confirm password"
          type="password"
          autoComplete="new-password"
          minLength="8"
          required
          value={form.password_confirm}
          onChange={update("password_confirm")}
          placeholder="Type the password again"
          hint={passwordsDiffer ? "The two passwords do not match." : undefined}
        />
        {config.turnstile_enabled && <Turnstile siteKey={config.turnstile_site_key} onToken={setToken} onError={setError} />}
        <SubmitButton loading={loading} className="!mt-6 w-full" disabled={config.turnstile_enabled && !token || passwordsDiffer}>
          Create account <ArrowRight size={16} strokeWidth={1.8} />
        </SubmitButton>
        {config.turnstile_enabled && !token && (
          <p className="micro text-center">The button unlocks when the human verification check finishes.</p>
        )}
        <p className="micro text-center leading-6">
          Protected by Cloudflare Turnstile. We confirm the address belongs to you before the account can sign in.
        </p>
      </form>
      <p className="mt-7 text-center text-[0.9375rem] text-[var(--color-ink-mute)]">
        Already registered? <Link className="link" to="/login">Sign in</Link>
      </p>
    </AuthShell>
  );
}
