# Page families: programmatic pages, free tools, language pages

## Programmatic / templated pages

### Check clicks-per-search before you build

Some queries are answered on the SERP itself. Language-pair translation ("english to hindi", tens of millions of searches) has a clicks-per-search of ~0.2–0.3, and most of those clicks go to the search engine's own translator. One site's pair pages ranked on page 1 with **63k impressions and 0 clicks** (CTR ~0.03% across the section). The closely related "translate this video/audio" queries had clicks-per-search around 1.0, five times better, and fitted the product.

Rule: **impressions without clicks are a negative signal.** If a family can't earn clicks even at position 5–8, don't scale it.

### Coverage vs quality

- Coverage wins until a core update. A competitor with ~2,300 pair pages drew ~550K visits/month; a site that expanded from ~150 to ~500 indexed pairs saw top-10 rankings jump from 14 to 114 in three weeks. Then a core update cut the competitor's section by 88% (pages stayed indexed but fell down the rankings).
- **De-template.** Measure shared text within each family. Families sharing 75–99% of their text (speech-to-text languages ~99%, translate pairs ~91%, language landing pages ~82%, competitor-vs-competitor ~75%) were the ones Google rejected (~27% of sitemap URLs in two families sat in "Crawled – not indexed").
- **Index only members with real demand.** Noindex odd combinations nobody searches for.
- The next lever after coverage is **hand-written content for members already at positions 4–12**, not more pages.
- **List/category pages with no text of their own** (directory categories) get rejected; noindex them or give each real unique copy.
- Feed every surface of a family (HTML, markdown twin, `llms.txt`, JSON-LD) from **one data module**, and edit the source, never the outputs.

## Free tools

The cheapest durable SEO asset when built right.

- **Client-side only:** nothing uploaded, no per-use cost, no daily cap, privacy as a feature. (Audio cutter/joiner/editor/converters, safe-zone checkers, ROAS calculators.)
- **Don't gate the output behind an email form,** especially one that doesn't store anything. It's dishonest UX and kills the tool's linkability.
- **Don't duplicate tools you already have.** First add internal links/CTAs to existing tools that rank with demonstrated demand.
- **Every tool page:**
  - shared metadata (OG/Twitter/robots) and canonical,
  - `WebApplication`/`SoftwareApplication` JSON-LD with a feature list, `HowTo` for the on-page steps, one `FAQPage`, `BreadcrumbList`,
  - head query in title/H1/description,
  - 1,000–1,900 words of real copy below the tool (what it does, how, limits, FAQ),
  - a markdown twin, an `llms.txt` entry, a hub listing and a sitemap entry,
  - ≥5 internal links in; a contextual link to the paid product where it genuinely fits,
  - usage tracking that never sends file contents.
- Tools can also be exposed as a free API/MCP: agents can then cite and use them.
- Check licences of client-side libraries (e.g. LGPL encoders; lazy-load them).
- Be honest about limits (e.g. "public videos only").

## Language and international pages

- **Language-first means actually in that language.** The winning Hindi page used `lang="hi"`, a Devanagari title and H1, and ~79% Hindi text. The losing page was `lang="en"` with ~6% Hindi. Ship one language as a test, then replicate.
- Use `hreflang` only for real localised pages with reciprocal tags.
- State per-language facts as text (e.g. the real number of voices available in that language).
- Know your geography: utility posts can attract heavy traffic from markets looking for free tools while buyer traffic comes from elsewhere. Report by country before celebrating.
- Non-English queries for a competitor's pricing (e.g. "X precios", "X preise") are a real gap only if you will localise properly.
