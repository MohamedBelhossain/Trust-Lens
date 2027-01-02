import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Camera, Fingerprint, Globe2, Link2, LogIn, ScanEye, ShieldCheck, UserPlus } from "lucide-react";
import { rememberPendingLink, normaliseLink } from "../services/pendingLink.js";

const steps = [
  { icon: Globe2, title: "Submit what you were sent", body: "A shop link, a product screenshot, or the full listing with price and seller details." },
  { icon: Fingerprint, title: "TRUSTLENS gathers evidence", body: "The listing classifier, price comparison, seller and URL signals, and a visual search for reused product photos." },
  { icon: ShieldCheck, title: "You read a priority, not a verdict", body: "Every report shows the signals behind it and says plainly what could not be checked." },
];

export default function Landing() {
  const [link, setLink] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  function startCheck(event) {
    event.preventDefault();
    const normalised = normaliseLink(link);
    if (!normalised) {
      setError("Paste a shop or product link, for example shop.example/item.");
      return;
    }
    rememberPendingLink(normalised);
    navigate("/register", { state: { link: normalised } });
  }

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#05080d] text-slate-200">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,rgba(244,154,102,.16),transparent_58%)]" />
      <header className="relative z-10 mx-auto flex w-full max-w-6xl items-center justify-between px-5 py-6 sm:px-8">
        <div className="flex items-center gap-3">
          <div className="grid size-10 place-items-center rounded-full border border-white/15 bg-white/[.06] text-white"><ScanEye size={19} /></div>
          <div>
            <div className="text-[13px] font-semibold tracking-[.23em] text-slate-100">TRUSTLENS</div>
            <div className="text-[9px] uppercase tracking-[.2em] text-slate-500">See the signals</div>
          </div>
        </div>
        <nav className="flex items-center gap-2">
          <Link to="/login" className="inline-flex min-h-10 items-center gap-2 rounded-full border border-white/12 px-4 text-xs font-medium text-slate-200 transition hover:border-white/25 hover:text-white"><LogIn size={14} />Login</Link>
          <Link to="/register" className="inline-flex min-h-10 items-center gap-2 rounded-full bg-[#f49a66] px-4 text-xs font-semibold text-[#21130e] transition hover:bg-[#ffb17e]"><UserPlus size={14} />Register</Link>
        </nav>
      </header>

      <main className="relative z-10 mx-auto w-full max-w-6xl px-5 pb-20 sm:px-8">
        <section className="pt-10 sm:pt-14">
          <div className="inline-flex items-center gap-2 rounded-full border border-white/[.13] bg-[#07101c]/60 px-3.5 py-2 text-[9px] font-medium uppercase tracking-[.22em] text-slate-300">
            <span className="size-1.5 rounded-full bg-teal-300" />Online shop fraud screening
          </div>
          <h1 className="mt-6 max-w-3xl text-[clamp(2.6rem,7vw,5.2rem)] font-semibold leading-[.92] tracking-[-.06em] text-white">
            Look closer before you pay<span className="text-[#f49a66]">.</span>
          </h1>
          <p className="mt-5 max-w-2xl text-sm leading-7 text-slate-300/85 sm:text-base">
            Paste the link you were sent. TRUSTLENS keeps it, and once you confirm your email it runs the review and
            opens the report for that link straight away.
          </p>

          <form onSubmit={startCheck} className="mt-7 max-w-2xl">
            <div className="flex flex-col gap-2 rounded-[18px] border border-white/[.14] bg-[#0b131d]/80 p-2 backdrop-blur sm:flex-row sm:items-center">
              <span className="hidden pl-2 text-slate-500 sm:block"><Link2 size={17} /></span>
              <input
                value={link}
                onChange={(event) => { setLink(event.target.value); setError(""); }}
                placeholder="shop.example/product or https://shop.example/product"
                aria-label="Paste the shop or product link"
                className="min-h-11 flex-1 bg-transparent px-3 text-sm text-white outline-none placeholder:text-slate-500"
              />
              <button className="inline-flex min-h-11 items-center justify-center gap-2 rounded-[12px] bg-[#f49a66] px-5 text-sm font-semibold text-[#21130e] transition hover:bg-[#ffb17e]">
                Check this link <ArrowRight size={15} />
              </button>
            </div>
            {error && <p className="mt-2 text-[11px] text-rose-300">{error}</p>}
            <p className="mt-2 text-[11px] text-slate-500">An account is needed to run a check and keep the report. A domain without https:// is fine.</p>
          </form>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <Link to="/register" className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-white/15 px-5 text-sm font-medium text-slate-200 transition hover:border-white/30 hover:text-white">Create an account</Link>
            <Link to="/login" className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-white/10 px-5 text-sm font-medium text-slate-300 transition hover:border-white/25 hover:text-white">I already have one</Link>
          </div>
        </section>

        <section className="mt-12 overflow-hidden rounded-[26px] border border-white/[.1] bg-[#070d17]/70 shadow-[0_30px_120px_rgba(0,0,0,.45)]">
          <img src="/verdict.png" alt="A TRUSTLENS review showing a HIGH review priority with the evidence behind it" className="w-full" />
        </section>

        <section className="mt-14 grid gap-4 sm:grid-cols-3">
          {steps.map(({ icon: Icon, title, body }) => (
            <div key={title} className="rounded-[20px] border border-white/[.08] bg-white/[.025] p-5">
              <div className="grid size-10 place-items-center rounded-xl border border-[#f49a66]/20 bg-[#f49a66]/[.08] text-[#f49a66]"><Icon size={18} /></div>
              <h2 className="mt-4 text-sm font-semibold text-slate-100">{title}</h2>
              <p className="mt-2 text-[12px] leading-6 text-slate-400">{body}</p>
            </div>
          ))}
        </section>

        <section className="mt-14 grid gap-6 rounded-[24px] border border-white/[.08] bg-white/[.02] p-6 sm:grid-cols-[1.1fr_.9fr] sm:p-8">
          <div>
            <h2 className="text-xl font-medium tracking-[-.03em] text-white">Image reuse is the signal people miss</h2>
            <p className="mt-3 text-[13px] leading-6 text-slate-400">
              Scam listings usually reuse a real product photo. TRUSTLENS builds a perceptual fingerprint and a visual
              embedding for the image you upload, searches the catalogue and earlier reports, and shows the products
              where the same image appears, with the similarity score and a link to each match.
            </p>
          </div>
          <ul className="space-y-2.5 text-[12px] text-slate-300">
            {[
              "Perceptual hash for near-identical copies",
              "MobileNetV2 embeddings for visually close products",
              "Reuse count carried into the final review priority",
              "Unknown stays unknown: no match is not a clean bill of health",
            ].map((line) => <li key={line} className="flex items-start gap-2"><ShieldCheck size={14} className="mt-0.5 shrink-0 text-teal-300" />{line}</li>)}
          </ul>
        </section>

        <footer className="mt-14 flex flex-col items-start justify-between gap-3 border-t border-white/[.07] pt-6 text-[11px] text-slate-500 sm:flex-row sm:items-center">
          <span className="inline-flex items-center gap-2"><Camera size={13} />Screening signals, not proof of fraud.</span>
          <span>Academic project · Python for data science</span>
        </footer>
      </main>
    </div>
  );
}
