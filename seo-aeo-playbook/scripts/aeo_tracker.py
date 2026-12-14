#!/usr/bin/env python3
"""Track how often AI answer engines name and cite your brand. Standard library only.

Sends each prompt in a prompts file to several engines through OpenRouter
(https://openrouter.ai), several samples each, then scores:
  * mention rate: answers that name the brand (non-branded prompts only)
  * citation rate: answers whose cited URLs include your domain
  * brand share: how often each tracked competitor is named
  * lost prompts: non-branded prompts where the brand is never named
  * top cited domains on lost prompts (your outreach list)

The prompts file (templates/prompts.json):
  {"brand": "Acme", "domain": "acme.com", "aliases": ["Acme AI"],
   "competitors": ["Foo", "Bar"],
   "prompts": [{"id": "t01", "text": "best tools for ...", "branded": false}, ...]}

Setup:  export OPENROUTER_API_KEY=...   (never commit it)
Usage:
  python3 aeo_tracker.py prompts.json --dry-run
  python3 aeo_tracker.py prompts.json --samples 3 --label 2026-12-01
  python3 aeo_tracker.py prompts.json --top 15 --quick --label test-2026-12-01  # prompt test
  python3 aeo_tracker.py prompts.json --ids t01,t02 --label 2026-12-08-fix1   # partial rerun

Results go to runs/<label>.json and runs/<label>.md. A partial run must use its own
label so it never overwrites a full baseline.

Notes:
  * The system prompt is neutral and carries no account or company context.
    Leaking who is asking (an email, a company name) inflates results.
  * API answers approximate the consumer apps. Treat results as direction.
  * Each run costs prompts x engines x samples calls; check your OpenRouter usage.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import date
from urllib.parse import urlparse

# Engines: OpenRouter model ids. ":online" adds OpenRouter's web search plugin.
# Edit to taste; keep them stable across runs so results stay comparable.
DEFAULT_ENGINES = {
    "chatgpt": "openai/gpt-5-mini:online",
    "perplexity": "perplexity/sonar",
    "gemini": "google/gemini-2.5-flash:online",
}
SYSTEM = ("You are a helpful assistant. Answer the user's question with specific, current "
          "recommendations. Name products or companies where relevant and cite your sources as URLs.")
URL_RE = re.compile(r"https?://[^\s)\]>\"']+")


def call(model: str, prompt: str, key: str, retries: int = 3) -> dict:
    body = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
    }).encode()
    for attempt in range(retries):
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions", data=body,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.loads(r.read())
            msg = data["choices"][0]["message"]
            text = msg.get("content") or ""
            urls = [a.get("url_citation", {}).get("url") for a in (msg.get("annotations") or [])
                    if isinstance(a, dict)]
            urls += data.get("citations") or []
            urls += URL_RE.findall(text)
            return {"text": text, "urls": sorted({u.rstrip(".,") for u in urls if u})}
        except (urllib.error.HTTPError, urllib.error.URLError, KeyError, TimeoutError) as e:
            if attempt == retries - 1:
                return {"error": str(e), "text": "", "urls": []}
            time.sleep(2 ** attempt * 3)
    return {"error": "unreachable", "text": "", "urls": []}


def named(text: str, names: list[str]) -> bool:
    t = text.lower()
    return any(re.search(r"(?<![a-z0-9])" + re.escape(n.lower()) + r"(?![a-z0-9])", t) for n in names)


def host(u: str) -> str:
    h = urlparse(u).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prompts")
    ap.add_argument("--samples", type=int, default=3)
    ap.add_argument("--ids", help="Comma-separated prompt ids for a partial rerun")
    ap.add_argument("--top", type=int, help="Only the top N discovery prompts (plus branded) - a prompt test")
    ap.add_argument("--quick", action="store_true", help="1 sample per engine: cheap first look at a prompt set")
    ap.add_argument("--label", help="Run label (default: today's date). Required for partial runs.")
    ap.add_argument("--engines", help='JSON object {"name": "openrouter/model"} to override engines')
    ap.add_argument("--out", default="runs")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = json.load(open(args.prompts))
    brand_names = [cfg["brand"], *cfg.get("aliases", [])]
    domain = cfg.get("domain", "").lower().removeprefix("www.")
    competitors = cfg.get("competitors", [])
    prompts = cfg["prompts"]
    if args.top:
        # Highest-priority discovery prompts (by "rank" when the file has it, else file order) + branded ones.
        disc = sorted((p for p in prompts if not p.get("branded")), key=lambda p: p.get("rank", 10**6))
        prompts = disc[:args.top] + [p for p in prompts if p.get("branded")]
        if not args.label:
            sys.exit("--top runs need --label (e.g. test-2026-12-14) so they don't overwrite a full baseline.")
    if args.quick:
        args.samples = 1
    if args.ids:
        wanted = set(args.ids.split(","))
        prompts = [p for p in prompts if p["id"] in wanted]
        if not args.label:
            sys.exit("Partial runs need --label so they don't overwrite a full baseline.")
    engines = json.loads(args.engines) if args.engines else DEFAULT_ENGINES
    label = args.label or date.today().isoformat()
    total = len(prompts) * len(engines) * args.samples
    print(f"{len(prompts)} prompts x {len(engines)} engines x {args.samples} samples = {total} calls -> {args.out}/{label}.*")
    if args.dry_run:
        for p in prompts[:5]:
            print(f"  {p['id']} {'[branded] ' if p.get('branded') else ''}{p['text']}")
        return 0
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        sys.exit("Set OPENROUTER_API_KEY")

    results = []
    for p in prompts:
        for eng, model in engines.items():
            for s in range(args.samples):
                r = call(model, p["text"], key)
                r.update(id=p["id"], engine=eng, sample=s, branded=bool(p.get("branded")),
                         mentioned=named(r["text"], brand_names),
                         cited=any(host(u) == domain or host(u).endswith("." + domain) for u in r["urls"]),
                         competitors=[c for c in competitors if named(r["text"], [c])])
                results.append(r)
                print(f"  {p['id']:5} {eng:10} s{s} mention={'Y' if r['mentioned'] else '-'} "
                      f"cite={'Y' if r['cited'] else '-'}{'  ERROR ' + r['error'] if r.get('error') else ''}")

    os.makedirs(args.out, exist_ok=True)
    with open(f"{args.out}/{label}.json", "w") as fh:
        json.dump({"label": label, "engines": engines, "results": results}, fh, indent=1)

    nb = [r for r in results if not r["branded"] and not r.get("error")]
    lines = [f"# AEO run {label}", "", "| Engine | Mention rate (non-branded) | Citation rate (non-branded) | Answers |",
             "|---|---|---|---|"]
    for eng in engines:
        rs = [r for r in nb if r["engine"] == eng]
        if rs:
            lines.append(f"| {eng} | {sum(r['mentioned'] for r in rs) / len(rs) * 100:.0f}% | "
                         f"{sum(r['cited'] for r in rs) / len(rs) * 100:.0f}% | {len(rs)} |")
    meta = {p["id"]: p for p in cfg["prompts"]}
    for field in ("intent", "words"):
        groups = defaultdict(list)
        for r in nb:
            groups[meta.get(r["id"], {}).get(field) or "-"].append(r)
        if len(groups) > 1:
            lines += ["", f"### Mention rate by {field}", ""]
            lines += [f"- {g}: {sum(r['mentioned'] for r in rs) / len(rs) * 100:.0f}% ({len(rs)} answers)"
                      for g, rs in sorted(groups.items())]
    by_prompt = defaultdict(list)
    for r in nb:
        by_prompt[r["id"]].append(r)
    lost = sorted(pid for pid, rs in by_prompt.items() if not any(r["mentioned"] for r in rs))
    lines += ["", f"**Lost prompts:** {len(lost)} of {len(by_prompt)}: {', '.join(lost)}", ""]
    lines += ["## Per prompt", "", "| id | intent | named | cited | who gets named instead | prompt |", "|---|---|---|---|---|---|"]
    for pid, rs in sorted(by_prompt.items(), key=lambda kv: meta.get(kv[0], {}).get("rank", 10**6)):
        others = Counter(c for r in rs for c in r["competitors"]).most_common(3)
        lines.append(f"| {pid} | {meta.get(pid, {}).get('intent', '')} | {sum(r['mentioned'] for r in rs)}/{len(rs)} | "
                     f"{sum(r['cited'] for r in rs)}/{len(rs)} | {', '.join(c for c, _ in others)} | "
                     f"{meta.get(pid, {}).get('text', '')[:70]} |")
    lines += [""]
    share = Counter(c for r in nb for c in r["competitors"])
    share[cfg["brand"]] = sum(r["mentioned"] for r in nb)
    lines += ["## Brand share (answers naming each brand)", ""]
    lines += [f"- {b}: {n / max(len(nb), 1) * 100:.0f}%" for b, n in share.most_common()]
    doms = Counter(host(u) for r in nb if r["id"] in lost for u in r["urls"])
    lines += ["", "## Most-cited domains on lost prompts (outreach list)", ""]
    lines += [f"- {d}: {n}" for d, n in doms.most_common(25)]
    br = [r for r in results if r["branded"] and not r.get("error")]
    if br:
        lines += ["", f"Branded prompts: named in {sum(r['mentioned'] for r in br)} of {len(br)} answers. "
                  "Check these answers for wrong facts about you."]
    errs = sum(1 for r in results if r.get("error"))
    if errs:
        lines += ["", f"{errs} call(s) failed and are excluded."]
    with open(f"{args.out}/{label}.md", "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
