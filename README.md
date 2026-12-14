# SEO + AEO Playbook (Agent Skill)

A field-tested SEO and AEO (answer-engine / GEO) skill for AI coding agents, plus five dependency-free scripts.

It's built from lessons learned running product marketing sites through several Google core updates and the arrival of AI answers. Each rule is something we got wrong, measured or fixed in production:

- **Diagnosis:** reading traffic drops correctly (slope vs cliff, partial-week artifacts, SEO-tool estimates vs Search Console), and filtering bot traffic.
- **Technical SEO:** noindex traps, host canonicalisation, sitemaps, honest `lastmod`, crawled-but-not-indexed triage.
- **Redirects and consolidation:** choosing a canonical by earned signals, staging 301s, measurement gates that can actually pass.
- **Content:** search intent, topical authority, programmatic page families, free tools, language pages, internal links and JSON-LD.
- **AEO:** why AI answers name competitors instead of you, how to measure it without fooling yourself, and what actually moves it.
- **Agent-ready sites:** robots.txt for AI crawlers (including the named-group trap), `llms.txt`, markdown twins, agent browsing.

## Install

The skill is the `seo-aeo-playbook/` folder (a `SKILL.md` with references, scripts and templates).

**Claude Code**

```bash
git clone https://github.com/team-listnr/OpenAEO
cp -r OpenAEO/seo-aeo-playbook ~/.claude/skills/
```

**Codex / Cursor / other agents:** copy `seo-aeo-playbook/` into the agent's skills folder (for example `~/.codex/skills/` or `.cursor/skills/`), or point the agent at `seo-aeo-playbook/SKILL.md`.

Then ask things like:

- "Our organic traffic dropped this week, is it real?"
- "Audit www.example.com for SEO and AI-crawler readiness"
- "Plan merging these five overlapping blog posts"
- "Why doesn't ChatGPT recommend us? Set up AEO tracking"
- "What are the top prompts we should track for our app?"
- "Write our llms.txt and robots.txt"

## Scripts

Python 3.9+, standard library only. Run from anywhere.

```bash
# Live audit: robots.txt (incl. named-group trap), AI crawler access, llms.txt,
# host redirects, AI-UA homepage, sitemap sweep (status, noindex, canonical,
# title/description length, H1, duplicate FAQ schema)
python3 seo-aeo-playbook/scripts/site_audit.py https://www.example.com --limit 200

# Search Console export: complete periods only, slope-vs-cliff drop classification,
# impression concentration, zero-click page-1 pages, branded share
python3 seo-aeo-playbook/scripts/gsc_diagnose.py ~/Downloads/example.com-Performance-on-Search-2026-12-01.zip --brand "example"

# Redirect map: duplicates, chains, loops, prefix conflicts; optional live single-hop check
python3 seo-aeo-playbook/scripts/check_redirects.py redirects.json --base https://www.example.com

# Top prompts to track for YOUR app: draft an intake from your site, fill it in,
# build a prioritised prompt set, then lint it
python3 seo-aeo-playbook/scripts/prompt_builder.py --from-site https://www.example.com > app.json
python3 seo-aeo-playbook/scripts/prompt_builder.py app.json --top 40 > prompts.json
python3 seo-aeo-playbook/scripts/prompt_builder.py --lint prompts.json

# Prompt test, then full AI answer tracking via OpenRouter (set OPENROUTER_API_KEY)
python3 seo-aeo-playbook/scripts/aeo_tracker.py prompts.json --top 15 --quick --label test-2026-12-01
python3 seo-aeo-playbook/scripts/aeo_tracker.py prompts.json --samples 3
```

`site_audit.py` and `check_redirects.py` exit with code 1 on errors, so you can run them in CI.

## Layout

```
seo-aeo-playbook/
  SKILL.md                 entry point: when to read what, 20 core rules, hard rules
  references/              12 topic guides (diagnosis, technical, redirects, titles,
                           content, page families, linking + schema, AEO, agent-ready
                           site, claims + copy, process + checklists)
  scripts/                 site_audit.py, gsc_diagnose.py, check_redirects.py,
                           prompt_builder.py, aeo_tracker.py
  templates/               robots.txt, llms.txt, app.json, prompts.json, redirects.json
```

## Principles

- Measure with first-party data before changing anything. "Wait" is often the right answer.
- Never invent facts, reviews, ratings or freshness.
- Treat redirects, unpublishing and noindexing a section as irreversible: stage them and get sign-off.
- When an integrity check fails, fix the page, not the check.

## Contributing

Issues and PRs welcome, especially new field notes with the data behind them and more checks for the scripts. Keep the scripts dependency-free.

## License

MIT. See [LICENSE](LICENSE).
