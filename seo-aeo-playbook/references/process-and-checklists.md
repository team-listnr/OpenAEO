# Process and checklists

## How to ship SEO changes

- **Find the data before asking for it:** earlier reports in the repo, Search Console exports already downloaded, analytics you can query, the live site.
- **Read-only investigation first** when a cause is unknown. Don't ship URL changes into an unexplained drop.
- **Owner gates on irreversible steps:** G1 a sample article before a batch, G2 the full metadata diff before patching, G3 the canonical + redirect list before 301s, G4 every push.
- **Pre-register thresholds** and write down what would change your mind. Revisit a gate's design before its decision date.
- **Freeze after a launch** (e.g. 28 days) so effects are attributable. A new launch ends the previous clean observation window; say so in the annotation.
- **Don't bundle** indexing-sensitive changes (robots, sitemap, canonical logic, redirects) in one deploy. One evening that shipped three of them made a later drop impossible to attribute.
- **Run an SEO integrity check in CI before every marketing deploy.** A green typecheck is not an SEO check. When it fails, fix the page.
- **Verify live after deploy:** fetch the page as Googlebot, check title/robots/canonical, curl every new redirect, confirm production actually deployed the merge (base branch, deploy log).
- **Don't "fix" honest signals** (a stale `lastmod`, an empty "updated" field).
- **Record owner decisions** (e.g. "this page family stays indexed", "the free demo limit stays") in the repo's agent instructions, with the date and reason, and reverse them only with new data and the owner's agreement.
- Reject link schemes (sister domains created to link to yourself).

## Integrity checks worth automating

| Check | Fails when |
| --- | --- |
| Metadata | Title > 60, description > 160, missing canonical, brand suffix duplicated, sibling pages with identical titles/H1s |
| Redirects | Duplicate sources, chains, loops, prefix conflicts, a source shadowing a published slug, code linking to a source, a retired slug 404ing |
| Sitemap | Lists a redirect source, a noindexed page, or a non-200 |
| Facts | Unverified evidence IDs, hardcoded numbers owned by the registry, expired dated claims (scan rendered output) |
| Competitor links | Any competitor-owned domain in rendered HTML |
| llms.txt | Over 20 KB, missing headings, bare `title: url` lines, images, query strings |
| Templates | Required sections/links missing on a page family (FAQ, TL;DR, related links, hub link) |

## Checklists

### New page

- [ ] Main query in title (≤60), H1 and description (≤160), near the front
- [ ] Canonical, indexable, shared metadata helper (OG/Twitter/robots)
- [ ] Answer in the first paragraph; tool or answer above the fold; nothing the product can't do
- [ ] One FAQ (visible = schema), breadcrumb, correct page-type schema
- [ ] ≥5 internal links in, a relevant product link out, no orphan
- [ ] In the sitemap, `llms.txt`, hub page; markdown twin if you use them
- [ ] Facts from the registry with a snapshot date
- [ ] CI SEO check + production build; live verification after deploy

### Traffic dropped

- [ ] GSC, complete days only; slope vs cliff; clicks vs impressions vs position
- [ ] Core-update calendar; a competitor's same section
- [ ] Deploy log including PR base branches; live sweep of sitemap URLs as Googlebot
- [ ] Bot-filtered first-party analytics, hour-matched
- [ ] Manual actions and crawl stats (owner)
- [ ] Recommend "wait" unless the data shows a cause you can fix

### Consolidation

- [ ] Canonical chosen by earned clicks/position, slug unchanged
- [ ] Distinct intents kept as survivors
- [ ] Merged content live before redirects; redirects live before unpublishing
- [ ] Map validated (no chains/loops); internal links updated; sitemap clean
- [ ] Staged: low-click sources first, measured gate, then earners
- [ ] Old → new map saved for reversal

### AEO sprint

- [ ] False or contradictory facts fixed on your site, `llms.txt`, directories, review sites
- [ ] Baseline with hidden identity, several engines, 3 samples
- [ ] For each lost prompt: cited URLs → pitch, answer-first page change, or gap page
- [ ] GitHub / Reddit / review-site / YouTube presence for the prompts that cite them
- [ ] Rerun changed prompt IDs with a label; weekly full rerun

### Agent-ready site

- [ ] robots.txt: one `*` group, or every rule repeated in each named group; AI crawlers allowed; content signals set
- [ ] `Content-Usage` header
- [ ] `/llms.txt` ≤20 KB, Markdown links, true facts; `/.well-known/llms.txt` redirect; footer link
- [ ] AI-UA homepage → Markdown (no noindex); Markdown 404; CORS on machine docs
- [ ] One duplicate-handling rule for markdown twins
- [ ] API/MCP discovery files only if live
