import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { CheckCircle2, MailWarning } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import { AuthShell } from "./Login.jsx";
import { Skeleton } from "../components/ui.jsx";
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

  return (
    <AuthShell
      title={state.status === "verified" ? "Email confirmed" : state.status === "failed" ? "Link not usable" : "Confirming your email"}
      subtitle={state.status === "verified" ? "Your account is active. Sign in to continue." : "This usually takes a second."}
    >
      <div className="flex flex-col items-start gap-4">
        {state.status === "working" && (
          <>
            <Skeleton className="h-4 w-40" />
            <Skeleton className="h-4 w-56" />
          </>
        )}
        {state.status === "verified" && (
          <>
            <CheckCircle2 size={26} strokeWidth={1.7} className="text-[var(--color-low)]" />
            <p className="body-text">{state.message} is confirmed.</p>
          </>
        )}
        {state.status === "failed" && (
          <>
            <MailWarning size={26} strokeWidth={1.7} className="text-[var(--color-high)]" />
            <p className="body-text text-[var(--color-high)]">{state.message}</p>
          </>
        )}
        {state.status === "verified" && (
          <button
            onClick={() => navigate("/login", { state: { email: state.email, verified: true } })}
            className="btn btn-primary mt-1"
          >
            {peekPendingLink() ? "Sign in and run the check" : "Go to sign in"}
          </button>
        )}
        {state.status === "failed" && (
          <Link to="/login" className="btn btn-secondary mt-1">Back to sign in</Link>
        )}
      </div>
    </AuthShell>
  );
}
