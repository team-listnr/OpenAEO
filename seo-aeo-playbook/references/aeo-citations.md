# AEO / GEO: getting named and cited in AI answers

## Measure first

Use a fixed prompt set and rerun it on a schedule (`scripts/aeo_tracker.py`). Build the set with `scripts/prompt_builder.py` and see [prompt-selection.md](prompt-selection.md) for how to pick and test prompts.

- **40–60 prompts**, split into: category/discovery ("best X for Y"), buyer comparisons ("X alternatives", "X vs Y"), pricing, use-case/vertical, stack/integration (API, MCP, CLI, Zapier/n8n), and a few **branded** prompts kept separate.
- **Several engines** (e.g. a ChatGPT-class model with web search, Perplexity, Gemini with search). One engine is directional only, and the engine buyers actually use may be the one you didn't measure.
- **3 samples per prompt per engine** (answers vary).
- **Metrics:** mention rate (non-branded), citation rate (your domain in sources), lost-prompt count, share of brand mentions vs competitors, cited domains on lost prompts.
- API answers approximate the consumer apps. Treat them as direction, not exact share of voice.
- **Hide your identity when sampling.** A run from a signed-in agent leaked the company email into context ("your email suggests you work at…") and inflated mentions from 0/24 to 6/18. Run from empty folders with a neutral system prompt and no account context.
- Partial reruns get their own label so they never overwrite a full baseline.
- One change per lost prompt, then rerun only those prompt IDs. Weekly full rerun. Give a launch 2–4 weeks; small weekly moves are noise.
- Complement with platform data where you have it: AI-citation counts from SEO tools (by platform), Bing Webmaster Copilot citations, and first-touch "AI assistant" as an analytics channel.

## What we found, every time

1. **AI knows you by name and doesn't recommend you.** Branded prompts: 9/9 correct. Non-branded: ~1% (one brand) and 0/24 (another).
2. **Your pages exist but aren't retrieved for non-branded queries.** For "Brand vs Competitor", an engine cited 14 of our pages; for "best Competitor alternatives", zero. It's discovery and authority, not missing pages.
3. **Third-party roundups decide the answer.** Lost prompts were dominated by listicle and roundup sites, Reddit, G2 and competitors' own blogs, docs and pricing pages. In one audit none of the cited "best X" lists named the brand; the one that did ranked it 8th of 8 with an outdated niche label.
4. **Developer prompts are answered from GitHub.** Repos, GitHub topic pages, awesome-lists and MCP roundups won API/MCP/CLI prompts, even when the brand was the only one in its category with an MCP server and CLI.
5. **Wrong facts come from your own surfaces and stale directories.** A developer page and `llms.txt` advertised a free API tier that had been shut down; the AI repeated it. Old prices came from review sites and directories; a user count came from a directory listing.
6. **Inconsistent numbers make answers hedge.** "Site says 1,000+, directories say 900+" style answers. Contradictions on your own site (banner vs pricing vs `llms.txt`) are the worst.
7. **Split review profiles never build volume.** Four profiles for one product on the same review site.

## What to do, in order

1. **Fix false and contradictory facts on your own pages and `llms.txt`.**
2. **One set of numbers everywhere**, then correct directories and review sites (pricing, counts, plan names); merge duplicate review profiles.
3. **Answer-first openings** on the pages that should be cited: the first sentence states what the product is and who it's for, in the words of the prompt. Comparison pages open with a one-line verdict and a dated comparison table with real prices and limits as text; say honestly where the competitor is better.
4. **FAQ entries that mirror the exact lost prompts.**
5. **Get into the roundups AI already cites.** Build a pitch sheet from the citation data: URL, which prompts it feeds, contact, angle (a specific fact you win on). Send 3–5 a week; track inclusion; rerun the prompts that page feeds. Also ask lists that rank you badly for a re-review with updated facts.
6. **GitHub presence** for developer prompts: a public repo for your SDK/MCP server with an answer-first README and topics matching the prompts; submit to the relevant awesome-lists and MCP registries.
7. **Reddit:** answer genuine recommendation threads that match lost prompts from a clearly identified founder/team account, a few per week. No sockpuppets.
8. **Review sites:** hand-picked review requests to happy paying customers (no blasts); add the review profile to `sameAs`.
9. **YouTube:** honest walkthroughs for the use cases you want to be recommended for.
10. **Gap pages** for prompts nobody owns (in practice: platform-specific use cases, "do it alone without equipment" questions, lip-sync / niche formats). Use the page template that already gets cited.
11. **Own your strongest niche prompt explicitly** (e.g. a specific language or vertical) in the first paragraph of the relevant page.
12. Once you're named, **audit what AI says about you** (branded accuracy check) and contest wrong claims at their source.

## Content signals that help citation

From GEO research and our own testing:

- Cite sources; add specific statistics with attribution and dates; include attributed quotations.
- Plain language, domain terms, clear structure (question headings, short answer paragraphs, tables as text).
- Snapshot dates on prices and comparisons; a methodology page for benchmarks; a glossary.
- Keyword stuffing reduces visibility.

## Realistic targets

From a ~1% non-branded baseline, a six-week sprint target of 10%+ mention rate, winning the developer/stack prompts on most engines, and cutting lost prompts by a quarter is ambitious but concrete. Report against the baseline every week.
