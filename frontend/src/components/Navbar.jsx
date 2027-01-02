import { useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { Clock3, LogOut, Menu, ScanEye, X } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";

const links = [
  { to: "/dashboard", label: "Scam check", end: true },
  { to: "/analyze", label: "Full review" },
  { to: "/history", label: "Reports" },
  { to: "/profile", label: "Profile" },
];

export default function Navbar() {
  const [open, setOpen] = useState(false);
  const { user, logout } = useAuth();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const isHome = pathname === "/dashboard";

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  return (
    <header className={`z-40 ${isHome ? "absolute inset-x-0 top-0" : "sticky top-0 border-b border-slate-800 bg-[#05080d]/90 backdrop-blur-xl"}`}>
      <div className={`mx-auto flex max-w-[1440px] items-center justify-between px-4 py-4 sm:px-6 lg:px-10 ${isHome ? "lg:py-5" : ""}`}>
        <NavLink to="/dashboard" className="flex items-center gap-3" onClick={() => setOpen(false)}>
          <div className={`grid size-10 place-items-center rounded-full border ${isHome ? "border-white/20 bg-white/[.07] text-white" : "border-teal-200/20 bg-teal-300/10 text-teal-200"}`}><ScanEye size={19} strokeWidth={1.7} /></div>
          <div><div className="text-[13px] font-semibold tracking-[.23em] text-slate-100">TRUSTLENS</div><div className={`hidden text-[9px] uppercase tracking-[.2em] sm:block ${isHome ? "text-slate-400" : "text-slate-500"}`}>See the signals</div></div>
        </NavLink>
        <button aria-label="Toggle navigation" onClick={() => setOpen((value) => !value)} className={`rounded-full border p-2.5 lg:hidden ${isHome ? "border-white/15 text-slate-200" : "border-slate-700 text-slate-300"}`}>{open ? <X size={18} /> : <Menu size={18} />}</button>
        <nav className={`${open ? `absolute left-4 right-4 top-full flex rounded-2xl border p-3 shadow-2xl ${isHome ? "border-white/10 bg-[#0a111b]/95 backdrop-blur-xl" : "border-slate-800 bg-[#10171e]"}` : "hidden"} flex-col gap-1 lg:static lg:flex lg:flex-row lg:items-center lg:border-0 lg:bg-transparent lg:p-0 lg:shadow-none`}>
          {[...links, ...(user?.is_staff ? [{ to: "/admin", label: "Admin" }] : [])].map(({ to, label, end }) => <NavLink key={to} to={to} end={end} onClick={() => setOpen(false)}>{({ isActive }) => <span className={`flex items-center gap-2 rounded-full px-3.5 py-2 text-[11px] font-medium transition ${isHome ? (isActive ? "bg-white/[.1] text-white" : "text-slate-300 hover:bg-white/[.06] hover:text-white") : (isActive ? "bg-[#f49a66]/10 text-[#ffb17e]" : "text-slate-400 hover:bg-white/[.04] hover:text-slate-200")}`}><span className={`size-1.5 rounded-full ${isActive ? "bg-current" : "bg-current opacity-40"}`} />{label}</span>}</NavLink>)}
        </nav>
        <div className="hidden items-center gap-3 lg:flex"><div className={`flex items-center gap-2 rounded-full border px-2 py-1.5 ${isHome ? "border-white/10 bg-white/[.04]" : "border-slate-800"}`}><div className="grid size-7 place-items-center rounded-full bg-slate-800 text-[10px] font-semibold text-[#f49a66]">{user?.username?.slice(0, 1).toUpperCase()}</div><div className="max-w-24 truncate pr-1 text-[11px] text-slate-300">{user?.username}</div></div><button onClick={handleLogout} title="Sign out" className="rounded-full p-2 text-slate-400 transition hover:bg-rose-400/10 hover:text-rose-200"><LogOut size={16} /></button></div>
      </div>
      {open && <div className="flex items-center justify-between border-t border-slate-800 px-5 py-3 lg:hidden"><span className="flex items-center gap-2 text-xs text-slate-400"><Clock3 size={15} />{user?.username}</span><button onClick={handleLogout} className="flex items-center gap-2 text-xs text-slate-400"><LogOut size={14} />Sign out</button></div>}
    </header>
  );
}
