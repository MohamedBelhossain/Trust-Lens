import { useEffect, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { LogOut, Menu, X } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";

const links = [
  { to: "/dashboard", label: "Scam check", end: true },
  { to: "/analyze", label: "Full review" },
  { to: "/history", label: "Reports" },
  { to: "/profile", label: "Profile" },
];

export function Wordmark({ className = "" }) {
  return (
    <span className={`flex items-center gap-2.5 ${className}`}>
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" className="shrink-0">
        <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="1.5" />
        <circle cx="12" cy="12" r="3.2" fill="currentColor" />
        <path d="M12 3v3.2M12 17.8V21M3 12h3.2M17.8 12H21" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      </svg>
      <span className="text-[0.8125rem] font-semibold tracking-[0.22em] text-[var(--color-ink)]">TRUSTLENS</span>
    </span>
  );
}

export default function Navbar() {
  const [open, setOpen] = useState(false);
  const { user, logout } = useAuth();
  const { pathname } = useLocation();
  const navigate = useNavigate();

  useEffect(() => { setOpen(false); }, [pathname]);

  useEffect(() => {
    if (!open) return undefined;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (event) => { if (event.key === "Escape") setOpen(false); };
    window.addEventListener("keydown", onKey);
    return () => { document.body.style.overflow = previous; window.removeEventListener("keydown", onKey); };
  }, [open]);

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  const allLinks = [...links, ...(user?.is_staff ? [{ to: "/admin", label: "Admin" }] : [])];

  return (
    <header className="sticky top-0 z-40 border-b border-[var(--color-line)] bg-[color-mix(in_srgb,var(--color-paper)_88%,transparent)] backdrop-blur-md">
      <div className="page flex h-16 items-center justify-between gap-4">
        <NavLink to="/dashboard" className="flex min-h-11 items-center rounded-md text-[var(--color-ink)]" aria-label="TRUSTLENS home">
          <Wordmark />
        </NavLink>

        <nav className="hidden items-center gap-1 md:flex" aria-label="Main">
          {allLinks.map(({ to, label, end }) => (
            <NavLink key={to} to={to} end={end} className="flex min-h-11 items-center whitespace-nowrap rounded-lg px-3">
              {({ isActive }) => (
                <span
                  className={`relative text-[0.9375rem] transition-colors duration-150 ${
                    isActive
                      ? "font-medium text-[var(--color-ink)]"
                      : "text-[var(--color-ink-mute)] hover:text-[var(--color-ink)]"
                  }`}
                >
                  {label}
                  <span
                    className={`absolute -bottom-1 left-0 h-px w-full origin-left bg-[var(--color-accent)] transition-transform duration-200 ${
                      isActive ? "scale-x-100" : "scale-x-0"
                    }`}
                  />
                </span>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <div className="hidden items-center gap-3 md:flex">
            <span className="flex items-center gap-2 text-[0.875rem] text-[var(--color-ink-soft)]">
              <span className="grid size-7 place-items-center rounded-full bg-[var(--color-paper-deep)] text-[0.75rem] font-medium text-[var(--color-ink-soft)]">
                {user?.username?.slice(0, 1).toUpperCase()}
              </span>
              <span className="hidden max-w-[9rem] truncate lg:inline">{user?.username}</span>
            </span>
            <button
              onClick={handleLogout}
              className="btn btn-ghost !min-h-11 !w-11 !px-0"
              title="Sign out"
              aria-label="Sign out"
            >
              <LogOut size={16} strokeWidth={1.7} />
            </button>
          </div>
          <button
            type="button"
            onClick={() => setOpen((value) => !value)}
            className="btn btn-secondary btn-sm !min-h-11 !w-11 !px-0 md:hidden"
            aria-expanded={open}
            aria-label={open ? "Close menu" : "Open menu"}
          >
            {open ? <X size={18} strokeWidth={1.8} /> : <Menu size={18} strokeWidth={1.8} />}
          </button>
        </div>
      </div>

      {open && (
        <div className="rise fixed inset-x-0 top-16 bottom-0 z-40 overflow-y-auto border-t border-[var(--color-line)] bg-[var(--color-paper)] px-[clamp(20px,5vw,48px)] pb-10 pt-4 md:hidden">
          <nav className="flex flex-col" aria-label="Mobile">
            {allLinks.map(({ to, label, end }) => (
              <NavLink key={to} to={to} end={end} onClick={() => setOpen(false)}>
                {({ isActive }) => (
                  <span
                    className={`flex min-h-[56px] items-center justify-between border-b border-[var(--color-line)] text-[1.125rem] ${
                      isActive ? "font-medium text-[var(--color-ink)]" : "text-[var(--color-ink-soft)]"
                    }`}
                  >
                    {label}
                    {isActive && <span className="size-1.5 rounded-full bg-[var(--color-accent)]" />}
                  </span>
                )}
              </NavLink>
            ))}
          </nav>
          <div className="mt-8 flex items-center justify-between">
            <span className="small">{user?.username}</span>
            <button onClick={handleLogout} className="btn btn-secondary btn-sm">
              <LogOut size={15} strokeWidth={1.7} /> Sign out
            </button>
          </div>
        </div>
      )}
    </header>
  );
}
