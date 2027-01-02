import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { BadgeCheck, KeyRound, MailWarning, Save, ShieldQuestion, UserRound } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import { useAuth } from "../context/AuthContext.jsx";
import { ErrorBanner, Field, PageHeading, Panel, SectionTitle, SubmitButton } from "../components/ui.jsx";

export default function Profile() {
  const { user, refreshUser, logout } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ first_name: "", last_name: "", email: "" });
  const [passwords, setPasswords] = useState({ current_password: "", new_password: "" });
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [changing, setChanging] = useState(false);

  useEffect(() => {
    if (user) setForm({ first_name: user.first_name || "", last_name: user.last_name || "", email: user.email || "" });
  }, [user]);

  const update = (key) => (event) => setForm((state) => ({ ...state, [key]: event.target.value }));

  async function saveProfile(event) {
    event.preventDefault();
    setSaving(true); setError(""); setNotice("");
    try {
      const { data } = await api.patch("/auth/profile/", form);
      await refreshUser();
      setNotice(data.detail || "Profile updated.");
    } catch (reason) { setError(getApiError(reason)); }
    finally { setSaving(false); }
  }

  async function changePassword(event) {
    event.preventDefault();
    setChanging(true); setError(""); setNotice("");
    try {
      const { data } = await api.post("/auth/password/", passwords);
      if (data.token) localStorage.setItem("trustlens.token", data.token);
      setPasswords({ current_password: "", new_password: "" });
      setNotice(data.detail || "Password updated.");
    } catch (reason) { setError(getApiError(reason)); }
    finally { setChanging(false); }
  }

  return <>
    <PageHeading eyebrow="Account" title="Your profile" description="The details on this account, and the settings only you can change." />
    {notice && <div className="mb-5 rounded-xl border border-teal-300/20 bg-teal-300/[.06] px-4 py-3 text-sm text-teal-100">{notice}</div>}
    <ErrorBanner>{error}</ErrorBanner>

    <div className="mt-5 grid gap-5 lg:grid-cols-[.9fr_1.1fr]">
      <Panel className="p-5 sm:p-6">
        <div className="flex items-center gap-3">
          <div className="grid size-14 place-items-center rounded-2xl border border-[#f49a66]/20 bg-[#f49a66]/[.08] text-lg font-semibold text-[#f49a66]">{(user?.name || user?.username || "?").slice(0, 1).toUpperCase()}</div>
          <div>
            <div className="text-base font-semibold text-slate-100">{user?.name || user?.username}</div>
            <div className="text-xs text-slate-400">@{user?.username}</div>
          </div>
        </div>
        <dl className="mt-5 space-y-3 text-sm">
          <div className="flex items-center justify-between gap-3"><dt className="text-slate-400">Email</dt><dd className="truncate text-slate-200">{user?.email || "—"}</dd></div>
          <div className="flex items-center justify-between gap-3"><dt className="text-slate-400">Email status</dt><dd className={`inline-flex items-center gap-1.5 ${user?.email_verified ? "text-teal-200" : "text-amber-200"}`}>{user?.email_verified ? <BadgeCheck size={15} /> : <MailWarning size={15} />}{user?.email_verified ? "Verified" : "Not verified"}</dd></div>
          <div className="flex items-center justify-between gap-3"><dt className="text-slate-400">Role</dt><dd className="text-slate-200">{user?.is_staff ? "Administrator" : "Analyst"}</dd></div>
          <div className="flex items-center justify-between gap-3"><dt className="text-slate-400">Member since</dt><dd className="text-slate-200">{user?.date_joined ? new Date(user.date_joined).toLocaleDateString() : "—"}</dd></div>
        </dl>
        <button onClick={async () => { await logout(); navigate("/login", { replace: true }); }} className="mt-6 w-full rounded-xl border border-white/10 px-4 py-2.5 text-xs font-medium text-slate-300 transition hover:border-rose-300/30 hover:text-rose-200">Sign out of this device</button>
      </Panel>

      <div className="space-y-5">
        <Panel className="p-5 sm:p-6">
          <SectionTitle icon={UserRound} title="Name and email" description="Changing the email address sends a new activation link and keeps the account locked until it is confirmed." />
          <form onSubmit={saveProfile} className="grid gap-4 sm:grid-cols-2">
            <Field label="First name" value={form.first_name} onChange={update("first_name")} placeholder="Mohamed" />
            <Field label="Last name" value={form.last_name} onChange={update("last_name")} placeholder="Belhossain" />
            <Field label="Email address" type="email" className="sm:col-span-2" value={form.email} onChange={update("email")} />
            <SubmitButton loading={saving} className="sm:col-span-2">Save changes <Save size={15} /></SubmitButton>
          </form>
        </Panel>

        <Panel className="p-5 sm:p-6">
          <SectionTitle icon={KeyRound} title="Password" description="Changing it signs out every other device." />
          <form onSubmit={changePassword} className="grid gap-4 sm:grid-cols-2">
            <Field label="Current password" type="password" autoComplete="current-password" required value={passwords.current_password} onChange={(event) => setPasswords((state) => ({ ...state, current_password: event.target.value }))} />
            <Field label="New password" type="password" autoComplete="new-password" minLength="8" required value={passwords.new_password} onChange={(event) => setPasswords((state) => ({ ...state, new_password: event.target.value }))} />
            <SubmitButton loading={changing} className="sm:col-span-2">Update password <ShieldQuestion size={15} /></SubmitButton>
          </form>
        </Panel>
      </div>
    </div>
  </>;
}
