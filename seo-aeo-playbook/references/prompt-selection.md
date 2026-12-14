# Choosing the prompts to track

The prompt set is the instrument. A bad set (too branded, too generic, all in your own jargon) produces a score that can't move or can't be trusted. This guide covers how to build one for any app; `scripts/prompt_builder.py` drafts it from a short intake file and `scripts/aeo_tracker.py --top N --quick` tests it.

## The shape of a good set

- **30–60 discovery prompts that never name you**, plus **3–5 branded prompts** scored separately (accuracy check, not visibility).
- **Cover every buying decision**, not just "best X":

| Intent | What the buyer is deciding | Example shape | Weight |
| --- | --- | --- | --- |
| `best` | Which tool in the category | "What is the best {category} in {year}?" | High |
| `alternatives` | Leaving a competitor | "What are the best {competitor} alternatives?" / "cheaper alternative to {competitor}" | High |
| `vs` | Choosing between named options | "{A} vs {B} for {use case}" | High |
| `persona` | Fit for who I am | "{category} for {audience}", "small agency needs … in 3 languages" | High |
| `job` | Doing a task, in buyer words | "how can I {job} without {obstacle}" | High |
| `vertical` / `platform` | Fit for my niche or stack | "best {category} for {Shopify stores}" | Medium |
| `price` | Cost, free options, rights | "how much does {category} cost", "free {category} that lets me {download}" | Medium |
| `viability` | Whether the category works at all | "does {category} actually work for {goal}?" | Medium |
| `trust` | Risk and rules | "will {platform} penalise {output}?", "who owns the rights?" | Medium |
| `capability` | A specific feature or model | "best tool for {feature}" | Medium |
| `stack` | API, MCP, CLI, automation | "is there an API/MCP server for {category}?" | Medium (high if you sell to developers) |
| `branded` | What AI says about you | "what is {brand}", "how much does {brand} cost", "{brand} vs {competitor}" | Accuracy only |

- **Mix category words and buyer words.** Category words are your industry's terms ("text to speech", "AI UGC"); buyer words are how someone with the problem talks ("i hate the sound of my own voice, how can i add narration without recording it"). Track both and report them separately: a brand can win category-word prompts and lose every buyer-word prompt, or the reverse.
- **Write like a person typing into a chat box:** lowercase is fine, constraints are good ("for a small store", "in spanish and hindi", "without hiring creators").
- **Include the "up for grabs" prompts** where answers name nobody strong. In one audit the two open prompts were exactly what the product does, and nobody was being recommended for them.
- **Include your strongest niche explicitly** (a language, vertical or format you're best at). Losing that prompt is the most fixable loss you have.
- **Name 3–6 real competitors** in alternatives/vs prompts: the ones buyers compare you with, plus any that keep appearing in answers (add them after the first run).
- **Tie each prompt to a target page** (or `null` if none exists). Prompts with no target page are your gap-page list.
- **Keep ids stable** (`d01`, `c03`…) so reruns stay comparable. Retire a prompt rather than editing its wording.

## Priority: which prompts are "top"

Score each candidate on:

1. **Buyer intent** (alternatives, vs, best, persona and job > price, trust > viability, capability).
2. **Buyer words** get a small bonus over category jargon (closer to real conversations).
3. **Specificity**: a prompt with your differentiator or niche (a language, vertical, integration) beats a generic one, because it's winnable.
4. **Diversity**: the top N should span intents, not be ten "best X" variants.

`prompt_builder.py` applies this scoring and picks the top N round-robin across intents.

## Testing the set before trusting it

`prompt_builder.py --lint prompts.json` checks:

- discovery prompts don't contain your brand or domain (they'd inflate the score),
- branded prompts are marked `branded: true`,
- no duplicates or near-duplicates,
- intent coverage (warns on a missing high-weight intent),
- the category/buyer word balance,
- unfilled `{placeholders}`.

Then a **quick test**: `aeo_tracker.py prompts.json --top 15 --quick --label test-YYYY-MM-DD` (1 sample per engine). Read the answers, not only the score:

- If an engine refuses or answers generically, reword the prompt.
- If every answer names the same 2–3 giants, the prompt is fine; it shows where you stand.
- Add competitors you hadn't listed but that keep appearing.
- Note which domains are cited: they're your outreach list.

Only then run the full baseline (all prompts, 3 samples, several engines) and freeze the set.

## Running it honestly

- **Hide your identity.** No account email, company name or project context in the system prompt or environment. A leaked email inflated one brand from 0/24 to 6/18 mentions.
- **Several engines, 3 samples each.** Answers vary run to run.
- **Partial reruns get their own label** so they never overwrite the baseline.
- **One change per lost prompt, then rerun those ids.** Weekly full rerun. Judge launches after 2–4 weeks.
