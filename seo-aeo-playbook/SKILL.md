---
name: seo-aeo-playbook
description: >-
  Field-tested SEO and AEO (answer-engine / GEO) playbook for product and SaaS
  marketing sites. Use when diagnosing a traffic drop, auditing a site's
  technical SEO, planning redirects or content consolidation, writing or fixing
  titles and meta descriptions, building programmatic or tool pages, getting a
  brand cited by ChatGPT / Perplexity / Gemini / Claude / AI Overviews, or
  making a site readable by AI crawlers and agents (robots.txt, llms.txt,
  markdown twins, JSON-LD). Ships runnable audit scripts for live sites, Google
  Search Console exports, redirect maps and AI-answer tracking.
license: MIT
compatibility: claude-code codex cursor opencode
---

# SEO + AEO Playbook

Lessons from running and repairing real product marketing sites through
several Google core updates and the rise of AI answers. Every rule here exists
because breaking it cost traffic, credibility or a week of work.

Two goals, one site:

| Goal | Win condition | Main levers |
| --- | --- | --- |
| **SEO** | Rank and get **clicked** in Google/Bing | Indexability, intent match, topical focus, internal links, honest metadata |
| **AEO / GEO** | Get **named and cited** in AI answers | Third-party roundups, answer-first pages, consistent facts, crawler access, `llms.txt` |

AI engines do not rank pages. They cite sources, and most of those sources are
not your site.

## How to use this skill

1. Identify the task, then read **only** the matching reference file(s):

| Task | Read |
| --- | --- |
| "Traffic dropped", "is this drop real", reading GSC/Ahrefs/analytics | [references/measurement-and-diagnosis.md](references/measurement-and-diagnosis.md) |
| Indexing, noindex, canonicals, robots, crawl budget, sitemaps, lastmod | [references/technical-seo.md](references/technical-seo.md) |
| Merging posts, 301s, choosing a canonical, retiring URLs | [references/redirects-and-consolidation.md](references/redirects-and-consolidation.md) |
| Titles, meta descriptions, CTR | [references/titles-and-descriptions.md](references/titles-and-descriptions.md) |
| Page content, search intent, topical authority, refreshes | [references/content-and-intent.md](references/content-and-intent.md) |
| Programmatic / templated page families, free tools, language pages | [references/page-families.md](references/page-families.md) |
| Internal links, hubs, structured data (JSON-LD), trust signals | [references/linking-and-schema.md](references/linking-and-schema.md) |
| Getting cited by AI answers, tracking AI visibility | [references/aeo-citations.md](references/aeo-citations.md) |
| "Which prompts should we track?", building or testing an AI-visibility prompt set | [references/prompt-selection.md](references/prompt-selection.md) |
| robots.txt for AI bots, `llms.txt`, markdown twins, agent-readable sites | [references/agent-ready-site.md](references/agent-ready-site.md) |
| Facts, numbers, claims, copy rules, competitor pages | [references/claims-and-copy.md](references/claims-and-copy.md) |
| Shipping SEO changes safely, gates, checklists | [references/process-and-checklists.md](references/process-and-checklists.md) |

2. Run the scripts instead of eyeballing (Python 3.9+, standard library only):

| Script | Use |
| --- | --- |
| `scripts/site_audit.py https://www.example.com` | Live audit: robots.txt (incl. the named-bot trap), AI crawler access, `llms.txt`, sitemap sweep (status, noindex, canonical, title/description length, H1, duplicate FAQ schema), host canonicalisation, AI-UA homepage |
| `scripts/gsc_diagnose.py path/to/export-folder-or-zip` | Reads a Search Console Performance export: drops partial trailing days/weeks, classifies a drop as **slope** (re-ranking) or **cliff** (de-indexing), concentration of impressions vs clicks, zero-click page-1 pages |
| `scripts/check_redirects.py redirects.json [--base URL]` | Static checks (duplicates, chains, loops, prefix conflicts) and optional live single-hop verification |
| `scripts/prompt_builder.py app.json --top 40` | Drafts the **top prompts to track for your app** from a short intake (category, competitors, audiences, jobs, niches), scored by buying intent and balanced across intents and buyer vs category words. `--from-site URL` drafts the intake; `--lint prompts.json` tests a prompt set (brand leaks, duplicates, coverage, placeholders) |
| `scripts/aeo_tracker.py prompts.json --top 15 --quick --label test-YYYY-MM-DD` | Prompt test: asks the top N prompts once per engine via OpenRouter and shows who gets named per prompt. Drop `--top/--quick` for the full baseline (mention rate, citation rate, brand share, rates by intent and by words, outreach domains). `--dry-run` to preview |

3. Use the templates in `templates/` (`robots.txt`, `llms.txt`, `app.json`, `prompts.json`,
   `redirects.json`) as starting points. Replace every placeholder; never ship
   a claim you can't back with a public, dated page.

## The 20 rules that matter most

1. **Trust Search Console for Google traffic.** Third-party "organic traffic" is an estimate (volume × assumed CTR) and its newest points are always incomplete. A cliff at the right edge of an SEO-tool chart is usually an artifact.
2. **Read the shape before guessing the cause.** A multi-day smooth decline with position worsening is re-ranking (algorithm). A 1–2 day cliff is de-indexing (noindex, robots, canonical, 404s).
3. **Core updates hit templated pages, self-serving listicles and competitor reviews first.** Know how much of your inventory is in those classes before an update, not after.
4. **Ranking without clicks is a liability.** Page-1 positions with ~0% CTR (the SERP answers the query itself) tell Google the page isn't useful. Check clicks-per-search before building a page family.
5. **Topical focus beats domain authority.** A small site that is entirely about one topic outranks a strong domain whose traffic is mostly about something else.
6. **Thin template families get rejected and drag the site.** Watch "Crawled – currently not indexed"; prune or rewrite before it grows.
7. **Most losses are self-inflicted.** Staging `noindex` promoted to production, a meta library overriding your robots tag, case-sensitive 404s, redirects merged into the wrong branch, unpublishing before the redirect ships.
8. **AI answers are built from third-party roundups, Reddit, review sites, GitHub and competitors' docs.** Getting into those beats publishing another page of your own.
9. **AI knows your brand when asked by name and won't recommend you unprompted.** Measure non-branded prompts separately.
10. **Wrong facts on your own pages get repeated by AI.** An `llms.txt` advertising a free tier that no longer exists will be quoted to buyers.
11. **One number everywhere.** Feed pages, schema, `llms.txt` and directories from one evidence registry with snapshot dates.
12. **Never fake freshness.** Don't bump `dateModified`/`lastmod` without a substantive edit. A truthful stale date beats a fresh lie.
13. **robots.txt named-bot sections replace the `*` section.** A bot that finds its own name ignores your general rules, including disallows and content signals.
14. **Stage redirects, measure, then do the risky ones.** Never bundle redirects with robots/sitemap/canonical changes in one deploy.
15. **Pre-register measurement gates against recent baselines.** Use clicks/impressions as primary metrics; position only as a drift-normalised guardrail.
16. **Low CTR is usually an impression-mix problem**, not a meta-description problem.
17. **Blog traffic doesn't reach the product unless you link it.** Add topic-matched product links at the template level.
18. **Off-topic traffic flatters the chart.** Exclude brand queries and viral off-topic posts before judging SEO.
19. **Free client-side tools are the cheapest durable SEO asset**: no running cost, no usage cap, linkable.
20. **Verify the live site, not the merged PR.** Check base branch, production deploy and a live fetch every time.

## Hard rules for any change this skill makes

- Do not invent facts, ratings, reviews, statistics, API routes or features. If a number is not on a public, dated page, it is not a public claim.
- Do not add `aggregateRating` without real, named on-page reviews.
- Do not stamp `updatedAt` / `dateModified` / `lastmod` for non-substantive edits.
- Do not link to competitor websites from comparison pages unless the site owner asks for it.
- Do not "fix" an integrity check by relaxing it. Fix the page.
- Ask before irreversible steps: 301s, unpublishing, bulk CMS patches, noindexing a section.
- Diagnose with data first. "Do nothing yet" is often the correct output of a traffic-drop investigation.
