# Measurement and diagnosis

Most bad SEO decisions start with a misread chart. Get the data right first.

## Which source to trust

| Source | What it really is | Use it for | Don't use it for |
| --- | --- | --- | --- |
| Google Search Console (GSC) | Real impressions and clicks from Google | Ground truth for Google traffic, position, CTR | Exact query→page attribution from CSV exports |
| Ahrefs / Semrush "organic traffic" | Estimate: keyword volume × assumed CTR at a modeled position | Competitor research, keyword discovery, ranking trends | Your own traffic, day-level changes, the latest week |
| Web analytics (GA4, Mixpanel, Clarity, PostHog) | Visits, if bots are filtered | Confirming there is or isn't a step change; conversions | Rankings; small changes (often ±40% noise at low volume) |
| AI-citation trackers | Sampled citations per AI platform | Trend in AI visibility | Exact share of voice |

Field notes:

- A third-party tool showed a sharp "cliff" in organic traffic two days after a content consolidation. GSC showed the freshest finalized days **up** 23% in clicks. The cliff was the tool's incomplete last data points.
- One SEO tool estimated a site at 2–3× the clicks GSC recorded, swinging on a handful of high-volume keywords it believed the site ranked for. One page family's "23K visits/month" spike was a single keyword the tool modeled at position 4; GSC showed position 27 and 2 clicks in six months.
- "Branded" traffic shares in SEO tools are misleading when keywords contain platform names (YouTube, TikTok, Instagram).
- SEO tools' Search Console sync can silently stop. Check the last synced date before reading any GSC view inside them.
- A tool showing "no rankings" for a page family can be a data gap; GSC showed those pages indexed at positions 23–57.
- An estimated 982 visits/month on a page that ranks #10 for a huge keyword turned out to be 1 recorded visit. A #10 is not clicks.

## Reading GSC exports

- Exports contain `Chart.csv`, `Queries.csv`, `Pages.csv`, `Countries.csv`, `Devices.csv`, `Search appearance.csv`, `Filters.csv`. Check `Filters.csv` for the search type (Web vs Discover vs News).
- **Query and Page tables are not joined.** "Page X ranks for query Y" from CSVs is inference. Use the API or the UI's page filter for real attribution.
- **The query table is capped at 1,000 rows.** Long-tail pages contribute nothing above the cutoff. Never build a decision gate on a query that may fall out of the export.
- **GSC lags ~2–3 days.** At low-to-mid volume, edge days usually arrive final; verify by comparing two exports' overlapping days.
- **Never bucket a partial week.** Bucketing two days as a "week" produced a fake −66% collapse from data that was actually +11%. `scripts/gsc_diagnose.py` drops incomplete trailing periods.
- **Average position is impression-weighted over a query mix.** When the mix changes (consolidation, new long-tail), position can worsen while clicks rise.
- **Normalise for site-wide drift.** If the whole site moved +2 positions in the window, one page moving +2 says nothing about your change.
- Combine `www` and apex rows when computing a page's numbers.
- The **Generative AI features** export (AI Overviews / AI Mode) is separate and has no query data. In one case AI-feature impressions grew 10× in two months to ~18% of all impressions, almost entirely on social how-to posts, with no effect on product pages.
- The **"Crawled – currently not indexed"** URL list comes from Indexing → Pages → export (a ~1,000-URL sample). The performance export doesn't include it.

## Diagnosing a drop

Run in this order. Stop when you have an explanation the data supports.

1. **Is the last point complete?** Partial day, partial week, SEO-tool right edge.
2. **Shape.** Slope (7+ days, smooth, position degrading) = re-ranking. Cliff (1–2 days, pages disappearing) = de-indexing or breakage.
3. **Clicks vs impressions.** Falling together = real visitors lost. Impressions only = AI-surface or navigational inventory moving (often harmless).
4. **External events.** Was there a confirmed or unconfirmed core update that week? Check industry trackers.
5. **Competitor control.** Did a comparable site's same section fall at the same time? If yes, it's the update.
6. **Deploy history for the window.** robots, sitemap, canonical, noindex, rewrites, redirects, meta libraries. Check each merged PR's **base branch**.
7. **Live sweep.** Every sitemap URL with a Googlebot UA: 200, `index,follow`, self-canonical, no `X-Robots-Tag: noindex` (`scripts/site_audit.py`).
8. **Owner-only checks.** GSC Manual Actions and Crawl Stats.
9. **First-party analytics**, bot-filtered and hour-matched for partial days.
10. **Device split.** Desktop impressions shrinking while mobile holds is a mix shift.

Then decide. Often the right recommendation is: **wait, keep measuring, change nothing.**

### Signatures seen in practice

| Pattern | Likely cause |
| --- | --- |
| −89% impressions over 7 days, position 6.5 → 10.9, CTR steady, recovery after ~3 weeks with no fix | Algorithm re-ranking of listicle/review-heavy inventory |
| Clicks −45% over a month during two core updates, position 7.8 → 10.9 | Core update hitting the dominant page family |
| Indexed pages −56% over three months, "Crawled – not indexed" growing | Google rejecting thin templated families |
| One section −88% at a competitor in the same window | Industry-wide update, not your change |
| Traffic to a case-variant URL (e.g. `/Tools`) collapses the week a 404 change ships | Self-inflicted: case-sensitive routing |
| Impressions down 40%, clicks at a record, CTR doubled | Healthy: low-value AI-surface impressions shed |

## Analytics hygiene

- **Bots can be half your pageviews.** One datacenter headless crawler produced ~50% of all marketing pageviews in a month. Signature: one datacenter city + one browser version, or screen 800×600 (headless default) / 412×823 (DevTools Pixel preset). User agent spoofed; no cookies (new user id per hit).
- **Filter by signature, not by country.** A country exclusion would have discarded every real visitor from that country.
- **Create a "traffic class" property** (human / datacenter_bot / headless_bot) and read a bot-filtered dashboard instead of raw pageviews.
- **Exclude the owner's own visits** before reading small numbers.
- **Origin-only referrers kill attribution.** If the marketing site sends only its origin as referrer, the app can't see which page or channel produced a signup. Pass landing page and first-touch source into the signup flow.
- **Track AI assistants as a channel.** In one case ChatGPT was the #2 signup source and converted to checkout at twice Google's rate, while the brand appeared in ~1% of non-branded AI answers (so most of it was branded/navigational).
- **Exclude brand queries and viral off-topic posts** from SEO baselines. One off-topic post was 13% of a site's clicks and produced no buyers.
