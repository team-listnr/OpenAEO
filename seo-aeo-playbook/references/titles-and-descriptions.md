# Titles and meta descriptions

## Rules

- **Title ≤ 60 characters, description ≤ 160** (aim 140–160 for new descriptions; leave accurate 100–139 ones alone). Use one shared helper that truncates at a word boundary.
- **Put the main query in the title, the H1 and the description**, near the front. An audit of 25 tool pages found the head phrase missing from the title, H1 or description on 11 of them.
- **Target the bigger phrasing.** A post built around "how to upload X to Instagram" (500/mo) never used "how to post X on Instagram" (900/mo). Check variants and People Also Ask before writing.
- **Don't append `| Brand`** if the root layout's title template already does.
- **The homepage title should contain the head term the homepage owns.** If the H1 targets it and the title doesn't, fix the title.
- **No two pages with the same title or description**, and no two pages targeting the same head term with near-identical titles/H1s (make sibling pages intent-distinct and enforce it in CI).
- Legal and utility pages need real descriptions too ("Company Privacy Policy" at 25 characters is a missed snippet).

## Fix only real defects

An audit of 123 blog descriptions found 26 real problems and left the rest alone:

| Defect | Count | Typical root cause |
| --- | --- | --- |
| Truncated mid-sentence with an ellipsis | 10 | A body paragraph pasted into the description field, then hard-cut |
| Clickbait / "read more" filler | 7 | Template copy |
| Outside the length band | 4 | Pasted article opening |
| Stale year contradicting the title | 2 | Title refreshed, description not |
| Factually wrong about the article | 3 | Body rewritten, description not |

## Low CTR is usually not a copy problem

Before rewriting snippets, check what the impressions are:

- Pages with the largest impression counts and lowest CTR often carry **AI-surface prompts and navigational queries** (e.g. 120+ queries about a famous competitor, ~55k impressions, 0 clicks). No description fixes that.
- A within-site test: the same competitor targeted by an "alternative" page and a "review" page at nearly the same position had 0.93% vs 0.22% CTR. The page type mattered, not the snippet.
- In one site, 8 pages held 63% of impressions and 28% of clicks. When that inventory moved, the impressions chart swung wildly and clicks barely changed.

Real snippet plays do exist: look for a page at positions 3–7 with thousands of impressions and near-zero clicks **on a query a human would click**. Shorten the title, answer the query in the description and the first paragraph.

## Coherence

If the title, H1 and slug describe one topic while the body and description describe another (bodies swapped during a bulk edit), Google's snippet becomes contradictory. Fix the body, not the description. Frame the value honestly: in one case nine such pages forfeited about one click per month combined; the fix was about coherence and cluster linking, not traffic.

## Bulk-patching metadata safely

1. Dry-run by default; print the full planned change set.
2. **Drift guard:** skip any document whose live value no longer matches the expected "before" (someone else edited it).
3. One commit per document, so failures are isolated and resumable.
4. Pre-flight validation: length band, banned characters, uniqueness within the batch and against the corpus.
5. Patch only the fields you mean to (description, plus `updatedAt` only if the owner has decided these count as substantive).
6. Refetch and assert after applying; spot-check three live pages (description, `og:description`, `twitter:description`).
7. Run the SEO check and production build.
