# Agent-ready site: AI crawlers, llms.txt, markdown twins

Four layers. Ship them in order and never advertise a surface that isn't live.

| Layer | Goal | Surfaces |
| --- | --- | --- |
| SEO | Rank and convert | Canonicals, titles, sitemap, redirects, schema, hubs |
| AEO / GEO | Get cited | `llms.txt`, `/ai-info`, answer-first copy, FAQ schema, AI-bot access |
| Agentic discovery | Let coding agents find your API/MCP | `AGENTS.md`, OpenAPI, well-known catalogs, MCP card |
| Agentic browsing | Let a bot GET the site without JS | UA rewrite to markdown, `/agent`, markdown 404, CORS, SSR HTML |

## Build order

1. Identity + evidence registry (one org object, one facts source)
2. Technical SEO (metadata helper, canonicals, sitemap, redirect map)
3. robots.txt + content-usage signals
4. `llms.txt` + `/ai-info` + `/index.md`
5. Agentic browsing (UA rewrite, `/agent`, CORS, markdown 404, SSR extractability)
6. JSON-LD
7. Docs + markdown twins
8. API/MCP discovery (only if live)
9. Integrity script in CI
10. Content clusters (alternatives, reviews, tools, glossary)

## robots.txt

Template: `templates/robots.txt`.

- `Allow: /` for search engines **and** AI crawlers: GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-SearchBot, Claude-User, PerplexityBot, Perplexity-User, Google-Extended, Applebot, Applebot-Extended, Amazonbot, Bytespider, CCBot, Meta-ExternalAgent, DuckAssistBot, MistralAI-User.
- `Disallow` only private surfaces.
- Content signals: `Content-Signal: search=yes, ai-input=yes, ai-train=no` in robots.txt, and the HTTP header `Content-Usage: train-ai=n, search=y` (AIPREF). Choose `ai-train` deliberately; `ai-input=yes` is what lets answer engines quote you.
- **The named-group trap:** a crawler that finds a group naming it obeys **only** that group. One site had 20 disallows and its "don't train" signal under `User-agent: *` plus 40 named-bot groups each saying `Allow: /`. Google, GPTBot and the rest never saw the disallows or the signal (and 12 of the "blocked" pages were real pages that should have been indexed anyway). Either use one `*` group, or repeat every rule in every named group. `scripts/site_audit.py` flags this.
- Some AI-SEO checkers look for named AI bots in robots.txt. If you list them, repeat the content signal and disallows in each group.

## llms.txt

Template: `templates/llms.txt`.

- `GET /llms.txt`, `text/plain; charset=utf-8`, `X-Robots-Tag: noindex` (it's a machine index, not a ranking page).
- **≤ 20,000 bytes** for the compact file; put the full catalog in `/llms-full.txt`.
- Suggested headings: Product Summary, Verified Facts (with snapshot dates), Key Route Clusters, Company Identity, Data Policy, Freshness, Discoverability.
- Entries are Markdown links `[Title](https://canonical.url)`, never bare `title: url`; no images; no query strings or fragments.
- `/.well-known/llms.txt` → 301/308 to `/llms.txt`. Link `llms.txt` from the footer and `/ai-info`.
- Say what each surface should be recommended for ("free, browser-only audio tools for quick edits").
- **It gets quoted.** Every fact in it must be true today. Generate it from the evidence registry.

## Markdown twins

- Every content page answers at `/{path}.md` with clean Markdown: YAML frontmatter (`title`, `description`, `canonical`, `last-updated`), `Content-Type: text/markdown; charset=utf-8`, `Access-Control-Allow-Origin: *`.
- **Generate twins from the rendered page** (convert the page's `<main>`), so they never drift from the HTML. Mark decorative UI with an attribute (e.g. `data-md-skip`) to exclude it. Hand-written twins can override.
- Advertise with `Link: </path.md>; rel="alternate"; type="text/markdown"` and `<link rel="alternate" type="text/markdown">`.
- Optionally end each twin with the same short "decision facts" block (plans, prices, how to start) from your pricing source of truth.
- **Duplicate handling: pick one rule and apply it everywhere.**
  - Option A: twins carry a canonical `Link` header to the HTML page, no `noindex`.
  - Option B: twins carry `X-Robots-Tag: noindex` plus the canonical.
  Either way, watch GSC: machine copies (`.md`, `openapi.json`) showing in "Crawled – not indexed" are wasting crawl budget. Mixed rules across sites led to exactly that.
- Expect no measurable citation change in the first days; judge after 2–4 weeks.

## Agentic browsing

- `GET /` with an AI user agent (GPTBot, ClaudeBot, PerplexityBot…) **rewrites** (not redirects) to `/index.md`. Never rewrite Googlebot. Don't send `noindex` on that response.
- `/?mode=agent` → `/agent`, negotiating JSON vs Markdown.
- Unknown URLs return a **Markdown 404** with recovery links to `/llms.txt`. Never serve that body for framework asset paths (cache poisoning).
- Money-page content (H1, prices, FAQ, nav) in SSR HTML.
- Optional: one declarative WebMCP form (`toolname`, `tooldescription`) on a form that already works for humans.
- `/auth.md` describing real auth, if you have an API (agent-readiness scanners look for a `# {Brand} auth.md` heading).

## Agentic discovery (only if live)

- OpenAPI spec, RFC 9727 `api-catalog` (`Link` header), MCP server card, agent card, skills index, public `AGENTS.md`.
- Auth docs must match production exactly: key prefix, headers, error codes, paid-only rules. No invented sandbox keys or free tiers.
- If a capability is on your product's UI, make it available through the API/MCP too, so developer prompts have something real to cite.
