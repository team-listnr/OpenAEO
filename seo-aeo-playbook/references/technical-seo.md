# Technical SEO

## Indexability baseline

Every indexable URL must:

- return **200** (not a redirect, not a soft 404),
- carry `index, follow` (or no robots meta) and **no** `X-Robots-Tag: noindex`,
- have a **self-referencing canonical** on the production host,
- render its H1, main copy, prices, FAQ and hub navigation in **server HTML** (crawlers and agents don't reliably run your JS),
- have exactly one H1 (use a visually hidden H1 if the design has none).

Sweep **every** sitemap URL with a Googlebot user agent, not a sample: `scripts/site_audit.py`.

## Host canonicalisation

- Pick one host (`https://www.example.com` or the apex) and 301 every other variant to it in **one hop**.
- Test the matrix: `http`/`https` × `www`/apex × a few deep paths. A common bug is `http://apex` → `https://apex` → `https://www` (two hops); fix it at the host/CDN level.
- Preview and alias domains are fine if they emit the production canonical.
- Test every host variant for TLS errors (a `www` returning a CDN 5xx/526 can sit unnoticed for weeks).
- Check case: if `/Tools` 404s and `/tools` works, add lowercase 301s. One site lost ~87% of a page's traffic to a case-sensitive 404 change.

## noindex traps

- **Meta libraries can override your robots tag.** In a Next.js pages-router site, `<NextSeo>` rendered after the page's own `<Head>` and its default robots tag won, so every intended `noindex` was ignored for months (hundreds of thin pages stayed indexed). Make sure any noindex reaches the component that actually renders the tag; verify in the rendered HTML.
- **Rewrites promote staging templates onto public URLs.** A staging template's hard-coded `noindex` reached a top commercial page via a rewrite. Audit rendered meta on every rewrite target.
- **New pages must use the shared metadata helper.** Pages built outside it shipped with no OG/Twitter tags and no robots tag.
- **A global canonical** (every page canonicalising to the homepage) can slip in through a layout. Check canonicals per template.
- Don't send `noindex` to AI crawlers on content you want cited (e.g. a markdown homepage served to AI user agents).

## robots.txt

See [agent-ready-site.md](agent-ready-site.md) for AI-crawler rules. Technical points:

- Keep it static (`/robots.txt` as a file) so nothing mutates it at request time.
- Disallow only private surfaces (`/api/`, app dashboard, admin, preview). Don't disallow real content pages "temporarily".
- **Named-bot groups replace the `*` group for that bot.** Repeat every rule inside each named group, or use only `*`.
- Declare `Sitemap:`.
- Confirm your CDN/WAF bot settings too. robots allowing a bot means nothing if the firewall blocks it.

## Sitemaps

- Only canonical, indexable, 200 URLs. **No redirect sources, no noindexed pages.**
- Build from published content only; an unpublished CMS document must drop out of the sitemap and blog index.
- **Shadowed slugs:** if a redirect source equals a published CMS slug, the redirect wins (the page is unreachable) but the sitemap still lists it. Filter redirect sources out of the sitemap or unpublish the document.
- Audit coverage: live pages missing from the sitemap, slugs that drifted, stale cached sitemaps.
- One flat `<urlset>` is fine below 50,000 URLs.

## lastmod and freshness

- `lastmod` = the content's real last substantive edit: `updatedAt ?? publishedAt`. A sub-second CMS timestamp is a good sign it came from content, not a constant.
- The same `updatedAt` field usually also drives the visible "Updated" line and Article `dateModified`. Stamping it for a redirect, typo or bulk import publishes fabricated freshness to readers and to structured data.
- **Don't bulk-bump hardcoded `lastmod` constants.** Telling Google 100+ pages changed on the same day is less credible than an old date. Move to per-page dates as pages are really revised.
- A real rewrite (e.g. retitling a page away from intent it shouldn't own) legitimately earns a fresh date.
- If an owner decides that a batch of SEO edits counts as substantive, record it as an explicit exception rather than changing the policy.

## Crawl budget and index quality

Triage "Crawled – currently not indexed" (export from GSC):

| Bucket | Action |
| --- | --- |
| Pages you want indexed, in sitemap, tagged index → Google rejects them | Improve them (unique content) or noindex + remove from sitemap |
| Pages already noindexed, last crawled before the noindex shipped | None; they drop out on recrawl |
| Junk (`_next/image`, CDN scripts, CSS, `?format=json`) | None |
| Machine copies (`.md`, `openapi.json`) competing with HTML | `X-Robots-Tag: noindex` or a canonical `Link` header to the HTML page |
| Real pages that matter to a target keyword cluster | Strengthen first |

A large rejected share can drag Google's view of the whole site, including good pages.

## Performance

- Lighthouse performance ≥ 90 on tool and landing routes (production build).
- Above-the-fold hero/banner images: preload, correct aspect ratio, no layout shift; lazy-load the rest.
