import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { BadgeCheck, MailWarning, Save, ShieldQuestion } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import { useAuth } from "../context/AuthContext.jsx";
import { ErrorBanner, Field, PageHeading, SectionTitle, SubmitButton } from "../components/ui.jsx";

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

  return (
    <>
      <PageHeading eyebrow="Account" title="Your profile" description="The details on this account, and the settings only you can change." />
      {notice && (
        <div className="mb-5 rounded-[10px] border border-[color-mix(in_srgb,var(--color-low)_22%,transparent)] bg-[var(--color-low-soft)] px-4 py-3 text-[0.9375rem] text-[var(--color-low)]">
          {notice}
        </div>
      )}
      <ErrorBanner>{error}</ErrorBanner>

      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,.85fr)_minmax(0,1.15fr)] lg:items-start">
        <section className="card card-pad">
          <div className="flex items-center gap-3">
            <span className="grid size-12 place-items-center rounded-full border border-[var(--color-line)] bg-[var(--color-paper)] text-[1.0625rem] font-medium">
              {(user?.name || user?.username || "?").slice(0, 1).toUpperCase()}
            </span>
            <div className="min-w-0">
              <div className="truncate text-[1.0625rem] font-medium">{user?.name || user?.username}</div>
              <div className="micro">@{user?.username}</div>
            </div>
          </div>

          <dl className="mt-6 space-y-3 border-t border-[var(--color-line)] pt-5 text-[0.9375rem]">
            <div className="flex items-center justify-between gap-3">
              <dt className="micro">Email</dt>
              <dd className="truncate font-medium">{user?.email || "—"}</dd>
            </div>
            <div className="flex items-center justify-between gap-3">
              <dt className="micro">Email status</dt>
              <dd className={`inline-flex items-center gap-1.5 font-medium ${user?.email_verified ? "text-[var(--color-low)]" : "text-[var(--color-mid)]"}`}>
                {user?.email_verified ? <BadgeCheck size={15} strokeWidth={1.8} /> : <MailWarning size={15} strokeWidth={1.8} />}
                {user?.email_verified ? "Verified" : "Not verified"}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-3">
              <dt className="micro">Role</dt>
              <dd className="font-medium">{user?.is_staff ? "Administrator" : "Analyst"}</dd>
            </div>
            <div className="flex items-center justify-between gap-3">
              <dt className="micro">Member since</dt>
              <dd className="font-medium">{user?.date_joined ? new Date(user.date_joined).toLocaleDateString() : "—"}</dd>
            </div>
          </dl>

          <button
            onClick={async () => { await logout(); navigate("/login", { replace: true }); }}
            className="btn btn-secondary mt-6 w-full"
          >
            Sign out of this device
          </button>
        </section>

        <div className="space-y-6">
          <section className="card card-pad">
            <SectionTitle title="Name and email" description="Changing the email address sends a new activation link and keeps the account locked until it is confirmed." />
            <form onSubmit={saveProfile} className="grid gap-5 sm:grid-cols-2">
              <Field label="First name" value={form.first_name} onChange={update("first_name")} placeholder="Mohamed" />
              <Field label="Last name" value={form.last_name} onChange={update("last_name")} placeholder="Belhossain" />
              <Field label="Email address" type="email" className="sm:col-span-2" value={form.email} onChange={update("email")} />
              <div className="sm:col-span-2">
                <SubmitButton loading={saving}>Save changes <Save size={15} strokeWidth={1.8} /></SubmitButton>
              </div>
            </form>
          </section>

          <section className="card card-pad">
            <SectionTitle title="Password" description="Changing it signs out every other device." />
            <form onSubmit={changePassword} className="grid gap-5 sm:grid-cols-2">
              <Field label="Current password" type="password" autoComplete="current-password" required value={passwords.current_password} onChange={(event) => setPasswords((state) => ({ ...state, current_password: event.target.value }))} />
              <Field label="New password" type="password" autoComplete="new-password" minLength="8" required value={passwords.new_password} onChange={(event) => setPasswords((state) => ({ ...state, new_password: event.target.value }))} />
              <div className="sm:col-span-2">
                <SubmitButton loading={changing}>Update password <ShieldQuestion size={15} strokeWidth={1.8} /></SubmitButton>
              </div>
            </form>
          </section>
        </div>
      </div>
    </>
  );
}
