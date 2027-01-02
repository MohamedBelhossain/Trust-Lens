import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { CheckCircle2, LoaderCircle, MailWarning } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import { AuthShell } from "./Login.jsx";
import { peekPendingLink } from "../services/pendingLink.js";

export default function Verify() {
  const { token } = useParams();
  const navigate = useNavigate();
  const [state, setState] = useState({ status: "working", message: "", email: "" });

  useEffect(() => {
    let active = true;
    api.get(`/auth/verify/${token}/`)
      .then(({ data }) => active && setState({ status: "verified", message: data.user?.email || "", email: data.user?.email || "" }))
      .catch((reason) => active && setState({ status: "failed", message: getApiError(reason) }))
    return () => { active = false; };
  }, [token]);

  return <AuthShell title={state.status === "verified" ? "Email confirmed" : state.status === "failed" ? "Link not usable" : "Confirming your email"} subtitle={state.status === "verified" ? "Your account is active. Sign in to continue." : "This usually takes a second."}>
    <div className="mt-7 flex flex-col items-center gap-3 text-center">
      {state.status === "working" && <><LoaderCircle size={26} className="animate-spin text-[#f49a66]" /><p className="text-sm text-slate-400">Checking your activation link…</p></>}
      {state.status === "verified" && <><CheckCircle2 size={28} className="text-teal-300" /><p className="text-sm text-slate-300">{state.message} is confirmed.</p></>}
      {state.status === "failed" && <><MailWarning size={28} className="text-rose-300" /><p className="text-sm text-rose-200">{state.message}</p></>}
      {state.status === "verified" && <button onClick={() => navigate("/login", { state: { email: state.email, verified: true } })} className="mt-2 inline-flex min-h-11 items-center justify-center rounded-xl bg-[#f49a66] px-5 text-sm font-semibold text-[#21130e] transition hover:bg-[#ffb17e]">{peekPendingLink() ? "Sign in and run the check" : "Go to sign in"}</button>}
      {state.status === "failed" && <Link to="/login" className="mt-2 inline-flex min-h-11 items-center justify-center rounded-xl border border-white/15 px-5 text-sm font-medium text-slate-200 transition hover:border-white/30">Back to sign in</Link>}
    </div>
  </AuthShell>;
}
