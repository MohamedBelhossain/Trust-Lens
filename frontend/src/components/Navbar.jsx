import { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { Activity, Boxes, Clock3, LayoutDashboard, Link2, LogOut, Menu, ScanSearch, ShieldCheck, Store, X } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";

const links = [
  { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/analyze", label: "Analyze listing", icon: ScanSearch },
  { to: "/seller", label: "Seller signals", icon: Store },
  { to: "/url", label: "URL check", icon: Link2 },
  { to: "/history", label: "History", icon: Clock3 },
];

export default function Navbar() {
  const [open, setOpen] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  return (
    <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-[#07111f]/90 backdrop-blur-xl">
      <div className="mx-auto flex max-w-[1440px] items-center justify-between px-4 py-3 sm:px-6 lg:px-10">
        <NavLink to="/" className="flex items-center gap-3" onClick={() => setOpen(false)}>
          <div className="grid size-10 place-items-center rounded-xl bg-teal-300 text-slate-950 shadow-lg shadow-teal-950/30"><ShieldCheck size={22} /></div>
          <div>
            <div className="text-sm font-bold tracking-[.2em] text-white">TRUSTLENS</div>
            <div className="hidden text-[10px] uppercase tracking-[.16em] text-slate-500 sm:block">Listing intelligence</div>
          </div>
        </NavLink>

        <button aria-label="Toggle navigation" onClick={() => setOpen((value) => !value)} className="rounded-lg border border-slate-700 p-2 text-slate-300 lg:hidden">
          {open ? <X size={19} /> : <Menu size={19} />}
        </button>

        <nav className={`${open ? "absolute left-0 right-0 top-full flex border-b border-slate-800 bg-[#0a1727] p-3 shadow-xl" : "hidden"} flex-col gap-1 lg:static lg:flex lg:flex-row lg:items-center lg:border-0 lg:bg-transparent lg:p-0 lg:shadow-none`}>
          {links.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={() => setOpen(false)}
              className={({ isActive }) => `flex items-center gap-2 rounded-lg px-3 py-2 text-sm transition ${isActive ? "bg-teal-300/10 text-teal-200" : "text-slate-400 hover:bg-white/5 hover:text-slate-100"}`}
            >
              <Icon size={16} />{label}
            </NavLink>
          ))}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <div className="flex items-center gap-2 border-l border-slate-800 pl-4">
            <div className="grid size-8 place-items-center rounded-full bg-slate-800 text-xs font-semibold text-teal-200">{user?.username?.slice(0, 1).toUpperCase()}</div>
            <div className="max-w-28 truncate text-xs text-slate-300">{user?.username}</div>
          </div>
          <button onClick={handleLogout} title="Sign out" className="rounded-lg p-2 text-slate-500 transition hover:bg-rose-400/10 hover:text-rose-200"><LogOut size={17} /></button>
        </div>
      </div>
      {open && <div className="flex items-center justify-between border-t border-slate-800 px-5 py-3 lg:hidden">
        <span className="flex items-center gap-2 text-xs text-slate-400"><Boxes size={15} />{user?.username}</span>
        <button onClick={handleLogout} className="flex items-center gap-2 text-xs text-slate-400"><Activity size={14} />Sign out</button>
      </div>}
    </header>
  );
}
