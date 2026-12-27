import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import { getApiError } from "../services/api.js";
import { AuthShell } from "./Login.jsx";
import { ErrorBanner, Field, SubmitButton } from "../components/ui.jsx";

export default function Register() {
  const { register } = useAuth();
  const [form, setForm] = useState({ username: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const update = (field) => (event) => setForm((state) => ({ ...state, [field]: event.target.value }));

  async function submit(event) {
    event.preventDefault(); setLoading(true); setError("");
    try { await register(form); }
    catch (reason) { setError(getApiError(reason)); }
    finally { setLoading(false); }
  }

  return <AuthShell title="Create your workspace" subtitle="Set up a protected analyst account">
    <ErrorBanner>{error}</ErrorBanner>
    <form onSubmit={submit} className="mt-6 space-y-4">
      <Field label="Username" autoComplete="username" minLength="3" required value={form.username} onChange={update("username")} placeholder="Choose a username" />
      <Field label="Email address" type="email" autoComplete="email" required value={form.email} onChange={update("email")} placeholder="analyst@company.com" />
      <Field label="Password" type="password" autoComplete="new-password" minLength="8" required value={form.password} onChange={update("password")} placeholder="At least 8 characters" />
      <SubmitButton loading={loading} className="mt-2 w-full">Create account <ArrowRight size={16} /></SubmitButton>
    </form>
    <p className="mt-6 text-center text-sm text-slate-400">Already registered? <Link className="font-medium text-[#f49a66] hover:text-[#ffb17e]" to="/login">Sign in</Link></p>
  </AuthShell>;
}
