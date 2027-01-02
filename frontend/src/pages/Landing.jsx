import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { rememberPendingLink, normaliseLink } from "../services/pendingLink.js";
import { Wordmark } from "../components/Navbar.jsx";
import verdictDesktop from "../assets/verdict.png";
import verdictMobile from "../assets/verdict-mobile.png";

const steps = [
  {
    number: "01",
    title: "Submit what you were sent",
    body: "A shop link, a product screenshot, or the full listing with price and seller details.",
  },
  {
    number: "02",
    title: "TRUSTLENS gathers evidence",
    body: "The listing classifier, price comparison, seller and URL signals, and a visual search for reused product photos.",
  },
  {
    number: "03",
    title: "You read a priority, not a verdict",
    body: "Every report shows the signals behind it and says plainly what could not be checked.",
  },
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
    <div className="min-h-screen bg-[var(--color-paper)]">
      <header className="page flex h-20 items-center justify-between">
        <Wordmark />
        <nav className="flex items-center gap-2" aria-label="Account">
          <Link to="/login" className="btn btn-ghost btn-sm !min-h-11">Log in</Link>
          <Link to="/register" className="btn btn-primary btn-sm !min-h-11">Create account</Link>
        </nav>
      </header>

      <main>
        <section className="page pb-14 pt-10 sm:pb-20 sm:pt-16">
          <div className="rise max-w-[46rem]">
            <div className="flex items-center gap-3">
              <span className="size-1.5 rounded-full bg-[var(--color-accent)]" />
              <span className="eyebrow">Online shop fraud screening</span>
            </div>
            <h1 className="serif mt-6 text-[clamp(2.75rem,7.4vw,5.25rem)] font-normal leading-[0.98] tracking-[-0.022em] text-[var(--color-ink)]">
              Look closer
              <br />
              before you pay.
            </h1>
            <p className="body-text measure mt-6 text-[1.0625rem] sm:text-[1.125rem]">
              Paste the link you were sent. TRUSTLENS keeps it, runs the review as soon as you sign in, and opens the
              report for that link straight away.
            </p>
          </div>

          <form onSubmit={startCheck} className="rise rise-1 mt-9 max-w-[42rem]">
            <label htmlFor="landing-link" className="field-label">Shop or product link</label>
            <div className="flex flex-col gap-2 sm:flex-row">
              <input
                id="landing-link"
                value={link}
                onChange={(event) => { setLink(event.target.value); setError(""); }}
                placeholder="shop.example/product"
                inputMode="url"
                autoComplete="url"
                aria-describedby="landing-link-note"
                className="field flex-1"
              />
              <button type="submit" className="btn btn-primary shrink-0">
                Check this link <ArrowRight size={16} strokeWidth={1.8} />
              </button>
            </div>
            {error && <p role="alert" className="mt-2 text-[0.875rem] text-[var(--color-high)]">{error}</p>}
            <p id="landing-link-note" className="field-hint">
              An account is needed to run a check and keep the report. Confirm your email once, then sign in. A domain without https:// is fine.
            </p>
          </form>
        </section>

        <section className="page pb-16 sm:pb-24">
          <figure className="rise rise-2">
            <div className="overflow-hidden rounded-[18px] border border-[var(--color-line)] bg-[var(--color-surface)]">
              <picture>
                <source media="(max-width: 640px)" srcSet={verdictMobile} width="390" height="820" />
                <img
                  src={verdictDesktop}
                  alt="A TRUSTLENS review showing a HIGH review priority, the decision sentence, and the evidence behind it"
                  width="1440"
                  height="1120"
                  className="h-auto w-full"
                />
              </picture>
            </div>
            <figcaption className="small mt-4 flex items-start gap-2">
              <span className="mt-2 size-1 shrink-0 rounded-full bg-[var(--color-ink-faint)]" />
              A real report: the decision first, the reasons in plain words, and the areas that were left unchecked.
            </figcaption>
          </figure>
        </section>

        <section className="border-y border-[var(--color-line)] bg-[var(--color-surface)]">
          <div className="page py-14 sm:py-20">
            <h2 className="eyebrow">How a check runs</h2>
            <div className="mt-8 grid gap-10 sm:grid-cols-3 sm:gap-8">
              {steps.map((step) => (
                <div key={step.number} className="sm:border-l sm:border-[var(--color-line)] sm:pl-6 sm:first:border-l-0 sm:first:pl-0">
                  <div className="num text-[0.8125rem] font-medium text-[var(--color-accent)]">{step.number}</div>
                  <h3 className="h3 mt-3">{step.title}</h3>
                  <p className="small mt-2">{step.body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="page py-14 sm:py-20">
          <div className="grid gap-10 lg:grid-cols-[1.05fr_.95fr] lg:gap-16">
            <div>
              <h2 className="h1 measure-tight">Image reuse is the signal people miss.</h2>
              <p className="body-text measure mt-5">
                Scam listings usually reuse a real product photo. TRUSTLENS builds a perceptual fingerprint and a visual
                embedding for the image you upload, searches the catalogue and earlier reports, and shows the products
                where the same image appears, with the similarity score and a link to each match.
              </p>
              <Link to="/register" className="btn btn-secondary mt-8">
                Run your first check <ArrowRight size={16} strokeWidth={1.8} />
              </Link>
            </div>
            <ul className="divide-y divide-[var(--color-line)] border-y border-[var(--color-line)]">
              {[
                ["Perceptual hash", "Finds near-identical copies, even after resizing."],
                ["MobileNetV2 embeddings", "Finds visually close products, not just exact copies."],
                ["Reuse count", "Carried into the final review priority."],
                ["Unknown stays unknown", "No match is not a clean bill of health."],
              ].map(([title, body]) => (
                <li key={title} className="py-5">
                  <div className="text-[0.9375rem] font-medium">{title}</div>
                  <div className="small mt-1">{body}</div>
                </li>
              ))}
            </ul>
          </div>
        </section>
      </main>

      <footer className="border-t border-[var(--color-line)]">
        <div className="page flex flex-col gap-2 py-8 text-[0.8125rem] text-[var(--color-ink-mute)] sm:flex-row sm:items-center sm:justify-between">
          <span>Screening signals, not proof of fraud.</span>
          <span>Academic project · Python for data science</span>
        </div>
      </footer>
    </div>
  );
}
