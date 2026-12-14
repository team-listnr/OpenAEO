# Facts, claims, copy and competitor pages

## Evidence registry

- Every public number (prices, counts, limits, ratings, user numbers) lives in **one registry** with an ID, a status (only verified entries may render) and a `snapshotDate`.
- Pages, JSON-LD, `llms.txt`, `/ai-info`, markdown twins and `AGENTS.md` all read the same IDs. Hardcoding the same price in three files is how drift ships.
- Fail CI when a page references an unverified/blocked ID, or hardcodes a number the registry owns (e.g. a language count).
- **Any user-facing change updates every agent-facing surface in the same change** (`llms.txt`, markdown pricing, `AGENTS.md`, well-known files).
- Keep the approved-claims list explicit and re-verify it. A "99.9% SLA" claim survived on a page for a product that no longer existed.

## Dated claims

- Claims with an expiry (a model name about to be retired, "new in 2026", a promotion) go in a dated-claims registry with `expiresAt` and a pre-written replacement.
- CI warns inside a window and **fails after expiry**, scanning rendered output (what's indexed), not just source.
- Provide a date override so you can prove the guard fires before the real date.

## Never publish

- Fabricated testimonials, ratings, review counts, statistics, case studies or "our survey of 40 brands" style claims.
- Internal metrics (customer counts you haven't chosen to publish, revenue, costs, margins, unit economics).
- Wrong-product boilerplate (copy pasted from another product template).
- Raw upstream vendor names or error strings in URLs, slugs or copy.
- Features that don't exist or have been shut down.

## Copy rules for SEO pages

- Direct, practical, evidence-oriented. Answer first.
- No keyword stuffing; no visible "Also searched as: …" lines.
- Avoid filler patterns: "it's not X, it's Y", reflexive "From X to Y", "Updated <date>" or "Opens in…" captions under CTAs.
- Use product names exactly as their owners spell them.
- Run a de-AI/humanizer pass on landing and comparison copy, keeping the concrete proof points.
- Keep visual brand consistency on rebuilt pages (one brand colour system).

## Competitor pages

- **Alternative pages:** H1 "#1 {Competitor} Alternative in {Year}" or "Best {Competitor} Alternative in {Year}"; a short pain block in concrete time/cost/speed terms; exactly two hero CTAs; migration guides in the body; at least one real prose section (H2 + 2 paragraphs), not cards and tables only; TL;DR; breadcrumb schema; related comparisons.
- **Review pages read as reviews first:** a small TL;DR card, the "What is X" overview on the first screen, pricing in one place, "Best for / Skip if" cards, your own pitch and testimonial lower down next to the comparison table. A pitch at the top reads like an ad and costs trust.
- **One URL per intent per competitor.** Map alternative, vs, review, "is X worth it" and blog reviews; choose owners from the data (the review page owns "is X legit / reviews" queries); fold thin guide variants into the owner.
- **De-optimise titles that leak another page's intent** (a review titled "…Features, Pricing & Alternatives" competes with the alternative page).
- **Treat weak competitor pages before deleting them.** A well-treated alternative page at position ~6.5 had 4× the CTR of a review page for the same brand.
- **Competitor-vs-competitor pages are thin by default**; noindex unless genuinely unique.
- Competitor reviews and "best X" listicles are the first content classes hit by review/listicle-focused updates. Keep them honest, specific and dated.
- Don't link to competitor sites by default. Enforce it on the rendered HTML (source scans miss data rendered from registries).
