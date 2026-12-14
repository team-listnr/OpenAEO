# Redirects and content consolidation

301s are the hardest SEO change to undo: Google caches them long after you remove them. Treat each one as irreversible.

## Rules

- Keep **one redirect map** (a data file) consumed by both the server config and a CI check, so they can't drift. Validate it with `scripts/check_redirects.py`.
- 301 or 308 (Next.js `permanent: true` emits 308; SEO-equivalent).
- **No chains, no loops, no path-prefix conflicts.** Destinations must be terminal 200 URLs. Keep a stage's destination set disjoint from its source set.
- **No internal link may point at a redirect source.** Update links in code and CMS bodies in the same change.
- **The sitemap must not list redirect sources.**
- **Order of operations:**
  1. Ship the merged content to the canonical (it should be at full strength on day one).
  2. Merge and **deploy** the redirects.
  3. Verify live (single-hop 301 → 200).
  4. Only then unpublish the old documents.
  Doing it backwards (unpublishing while the redirect PR sat unmerged) left six URLs with ~18k impressions/year hard-404ing.
- **Check the PR's base branch.** A redirect PR merged into a feature branch instead of `main` "shipped" with green checks and never reached production.
- **Don't bundle** redirects with robots, sitemap or canonical-logic changes. Ship host canonicalisation as its own deploy.
- **Keep the full old → new map** in the repo for reversal.
- Add a CI check that fails when a retired slug 404s without a redirect.

## Choosing the canonical

- **Choose by earned signals, not slug aesthetics.** In one cluster the "cleanest evergreen slug" earned half the clicks of a year-stamped sibling, ranked worse, didn't rank for its own namesake query, and its title didn't contain the phrase. The sibling won.
- **Don't rename the winner.** Renaming forfeits the signals you chose it for.
- **Port the depth.** The winning URL may have the thinnest body; merge the best sections of the longer sources into it.
- **Keep distinct intents as separate survivors.** "Free / no watermark", "ad generator", an evaluation-stage buyer's guide and an adjacent topic each kept their own URL. Merge only true duplicates.
- **Fix the canonical's own defects in the merge:** quick lists that promise more items than the body covers, off-topic FAQs, missing pricing.
- **Drop unverifiable statistics on merge** (unattributed "engagement jumps 28%" style numbers) and any wrong-product boilerplate. Keep arithmetic that is self-evident.
- **Prefer canonical tags and title/H1 disambiguation over 301s** for pages that work once treated.

## Staging

1. Stage 1: redirect the zero/low-click sources.
2. Measure 2–3 weeks on the cluster's tracked head queries and the canonical's clicks/impressions.
3. Stage 2: redirect the sources that still earn clicks, only if the gate passes.

### Designing the gate (learn from a broken one)

A gate required the canonical to reach position ≤ 10.1, from a **12-month** baseline (9.06) that blended good older months with a weak recent quarter. On the day the redirects shipped the page was already at 12.21, so the gate was **unpassable on day zero**, and its failure branch prescribed reverting redirects that had caused no harm (12.21 → 12.24, clicks 4 → 4).

Rules:

- Baselines from the **trailing recent window** ending the day before the change.
- Primary criteria: clicks and impressions (consolidation is supposed to change the query mix, which moves average position).
- Position only as a wide breakdown guardrail and as a delta **normalised for site-wide drift**.
- Every criterion must be measurable from the data you will actually have (no queries that may fall out of a 1,000-row export).
- Re-check the gate's design before the decision date, not at it. Preserve the superseded version.

## Expected result

A well-run consolidation of low-traffic duplicates is usually invisible in traffic: in one case the six retired URLs earned under 1 pageview/day combined and the canonical went from 0.45 to 1.0/day. Its value is coherence, crawl efficiency and stronger internal linking. Say so honestly instead of promising a traffic win.
