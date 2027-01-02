# The interface, and why it looks like this

The app is read in two moods: a shopper checking one link, and someone reading a report
afterwards. The design separates them. The interface is a tight grotesque; the words that
carry the judgement are set in a serif, at reading size.

## What the system is

- **Type.** Instrument Sans for the interface (400–600, tight tracking on display sizes),
  Newsreader for the decision sentence, the report prose and the landing headline. Both are
  self-hosted woff2 and preloaded, so there is no font flash and no external request.
- **Scale.** Display `clamp(2.5rem, 6.2vw, 4.5rem)` at −0.042em; headings 1.375–2.75rem;
  body 1rem/1.65 with a 62ch measure; the smallest text on the page is 12px, and it is only
  ever a label.
- **Colour.** Warm paper `#F7F5F1`, ink `#17140F`, one accent (`#1D3B5C`) and hairline
  neutrals. Risk colour (red, amber, green) appears only on a verdict, desaturated so it sits
  on paper without shouting. No gradients, no glass, no decorative colour.
- **Space.** An 8-point rhythm, 20–48px page gutters, 16px card radius with a 1px border and
  no shadow. Space is what makes the verdict feel like a document rather than a dashboard.
- **Motion.** 150–250ms, `cubic-bezier(.22,.61,.36,1)`, opacity and 6px of translate, nothing
  that delays reading. `prefers-reduced-motion` turns all of it off.
- **States.** Focus rings on everything focusable, hover and disabled states, skeletons
  instead of spinners on the page loader, history, dashboard and admin, and empty states that
  say what to do next. Touch targets are at least 44px; there is no horizontal scroll at 390.

## What the report does

The first thing on the page is one sentence a shopper can act on, set in the serif. Under it
the priority number and a quiet meter, then the reasons in numbered order, then the evidence,
the reused images, and finally what could not be checked. The uncertainty is part of the
layout, not a footnote.

## What was deliberately kept

Every function and every one of the eighteen earlier review fixes: the link field first on the
landing page, the single decision sentence, the advanced panel behind an explicit toggle, drag
and drop on the image field, copy summary, the two check tabs, the pending-link handoff through
registration, the resend flows, and the admin toggles. No product behaviour changed.

The backend, the API contract and the tests are untouched.
