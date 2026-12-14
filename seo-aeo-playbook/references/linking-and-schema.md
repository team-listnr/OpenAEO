# Internal links, hubs and structured data

## Internal linking

- **Product links at the template level.** In one site the blog brought 64% of clicks, and 7 of the 11 top posts had no product link in the body. A template-level CTA chosen by post topic reaches every post with one change.
- **One in-sentence product link per top post** with a descriptive anchor. Use absolute canonical URLs inside sentences rather than a link list.
- **Replace generic "related posts."** Six of eleven top posts showed the same three unrelated posts. Use topic-matched related links.
- **Link new pages from pages that already have impressions.** A new post had zero inbound links from sibling posts with 27k impressions; it never got indexed.
- **No orphans.** Pages reachable only via the sitemap rank poorly. Example fix for a tool family: the hub links every member, each member links the next few siblings, every tool links the core tools; every page has ≥5 inbound links.
- **Hub/spoke clusters with breadcrumbs:** `Home > Hub > Item`, 6–9 curated related items per hub, a 300–400-word hub intro and FAQ.
- **Blog → product-family links.** Before a linking pass, in-article links reached 4 of 60 language pages and 0 of 158 pair pages.
- **Point head-term anchors at the one owner page** for that term so siblings stop splitting it.
- **Cluster briefs** work well with explicit link quotas, e.g. each post gets 2 inbound + 2 outbound cluster links + 3 links to existing money pages.
- **Enforce in CI:** required links on templates (detail → hub, detail → matching solution page; comparison pages ≥2 adjacent links) and "no internal link to a redirect source".

## Structured data (JSON-LD)

- **One `@graph` per page, deduplicated by `@id`.** Organization `@id` = `https://www.example.com/#organization`, reused everywhere. Never emit a second Organization with a different name or URL.
- **At most one `FAQPage` per URL**, and its questions and answers must match the **visible** FAQ text. A page whose FAQ schema described questions shown nowhere on the page was in a set that lost rankings. If a page has its own FAQ schema component, turn off any built-in FAQ JSON-LD.
- **`aggregateRating` only with real, named on-page `Review` nodes.** A hard-coded rating (e.g. "4.8 from 10,000 reviews") on every Product schema and invented reviews are spam signals.
- Types worth using: `Organization`, `WebSite`, `SoftwareApplication`/`WebApplication` (with feature list and offers), `FAQPage`, `HowTo` (only for steps on the page), `BreadcrumbList`, `Article` (honest `datePublished`/`dateModified`, real author), `ItemList` for related sections, `VideoObject` (ISO-8601 durations, absolute media URLs), `Person` for authors.
- **Identity from one object.** Name, founding year, `sameAs` profiles (that actually exist: LinkedIn, X, GitHub, G2…), HQ country, support email, all from one config that feeds schema, footer and `llms.txt`. Fail CI if a surface hardcodes them.
- Validate on every deploy (Rich Results test + schema validator) and keep an inventory of schema per top URL.

## Trust signals (E-E-A-T)

- Author bios with `Person` schema on editorial content.
- "Last updated" lines driven by the real edit date.
- A methodology page for comparisons/benchmarks, with dates.
- Legal/compliance notes where relevant (downloaders: responsible use, copyright).
- Visible contact/support routes.
