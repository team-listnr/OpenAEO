#!/usr/bin/env python3
"""Draft the top AI-answer prompts to track for your app, and lint a prompt set.
Standard library only.

Three modes:

  1. Draft an intake file from your live site (you then edit it):
       python3 prompt_builder.py --from-site https://www.example.com > app.json

  2. Build a prioritised prompt set from the intake (templates/app.json):
       python3 prompt_builder.py app.json --top 40 > prompts.json
       python3 prompt_builder.py app.json --top 40 --expand 10 > prompts.json   # + LLM buyer-voice prompts

  3. Lint any prompt set before you trust it:
       python3 prompt_builder.py --lint prompts.json

The output is the format aeo_tracker.py reads. Quick-test the top of it with:
       python3 aeo_tracker.py prompts.json --top 15 --quick --label test-YYYY-MM-DD

Scoring: intent weight (alternatives/vs/best/persona/job highest) + a bonus for
buyer words over category jargon + a bonus for prompts carrying your niche or
differentiator. The top N are picked round-robin across intents so the set
covers every buying decision. See references/prompt-selection.md.
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import re
import sys
import urllib.request
from datetime import date
from html.parser import HTMLParser

INTENT_WEIGHT = {
    "alternatives": 10, "vs": 9, "best": 9, "persona": 9, "job": 9,
    "vertical": 7, "price": 7, "trust": 6, "viability": 6, "capability": 6,
    "stack": 6, "branded": 0,
}
ID_PREFIX = {
    "best": "d", "alternatives": "a", "vs": "c", "persona": "u", "job": "j", "vertical": "v",
    "price": "p", "trust": "r", "viability": "w", "capability": "f", "stack": "s", "branded": "b",
}

# (intent, words, template). Placeholders come from the intake file.
TEMPLATES = [
    ("best", "category", "What is the best {category} in {year}?"),
    ("best", "category", "What are the most popular {category_plural} right now, and which one should I pick?"),
    ("best", "category", "best {synonym} for beginners"),
    ("best", "buyer", "what do people use to {job}? i want something quick and not too expensive"),
    ("alternatives", "category", "What are the best {competitor} alternatives?"),
    ("alternatives", "buyer", "is there a cheaper alternative to {competitor}?"),
    ("alternatives", "buyer", "{competitor} isn't working well for me, what should i switch to?"),
    ("vs", "category", "{competitor} vs {competitor2}: which is better?"),
    ("vs", "buyer", "{competitor} or {competitor2} for {audience}?"),
    ("persona", "category", "best {category} for {audience}"),
    ("persona", "buyer", "i'm {audience_singular}, what should i use to {job}?"),
    ("persona", "category", "{category} with {niche}"),
    ("job", "buyer", "how can i {job} without {obstacle}?"),
    ("job", "buyer", "whats the easiest way to {job}?"),
    ("vertical", "category", "best {category} for {vertical}"),
    ("vertical", "buyer", "what do {vertical} use for {feature}?"),
    ("vertical", "category", "which {category} works with {platform}?"),
    ("price", "category", "How much do {category_plural} cost? Which has the best value?"),
    ("price", "category", "is there a free {synonym} that {free_need}?"),
    ("price", "buyer", "how much does {competitor} cost and is it worth it?"),
    ("price", "category", "cheapest {category} with commercial rights"),
    ("viability", "buyer", "do {category_plural} actually work for {goal}?"),
    ("viability", "buyer", "is it worth paying for {a_category} if you are {audience_singular}?"),
    ("trust", "buyer", "who owns the rights to content made with {category_plural}? can i use it commercially?"),
    ("trust", "buyer", "will {platform} penalise content made with {category_plural}?"),
    ("capability", "category", "best tool for {feature}"),
    ("capability", "buyer", "how do i {feature_verb}?"),
    ("stack", "category", "Is there {a_category} with an API?"),
    ("stack", "category", "Is there {a_category} with an MCP server I can use from Claude or ChatGPT?"),
    ("stack", "buyer", "how can i automate {category} work in bulk with n8n or zapier?"),
    ("branded", "category", "What is {brand} and what is it used for?"),
    ("branded", "category", "How much does {brand} cost?"),
    ("branded", "category", "Is {brand} legit? What do users say?"),
    ("branded", "category", "{brand} vs {competitor}: which is better?"),
]

GENERIC_FALLBACK = {"goal": "a small business", "obstacle": "hiring someone", "free_need": "is actually usable"}


def plural(s: str) -> str:
    if s.endswith(("s", "x", "ch", "sh")):
        return s + "es"
    if s.endswith("y") and not s.endswith(("ay", "ey", "oy", "uy")):
        return s[:-1] + "ies"
    return s + "s"


def singular_audience(a: str) -> str:
    a = a.strip()
    words = a.split()
    if words and words[-1].endswith("s") and not words[-1].endswith("ss"):
        words[-1] = words[-1][:-1]
    s = " ".join(words)
    return ("an " if s[:1].lower() in "aeiou" else "a ") + s


def expand_template(t: str, app: dict) -> list[str]:
    """All fillings of one template, capped per template to avoid explosion."""
    comps = app.get("competitors", [])
    jobs = app.get("jobs", [])
    pools = {
        "category": [app["category"]],
        "category_plural": [plural(app["category"])],
        "a_category": [("an " if app["category"][:1].lower() in "aeiou" else "a ") + app["category"]],
        "synonym": app.get("category_synonyms") or [app["category"]],
        "year": [str(app.get("year", date.today().year))],
        "brand": [app["brand"]],
        "competitor": comps,
        "audience": app.get("audiences", []),
        "audience_singular": [singular_audience(a) for a in app.get("audiences", [])],
        "niche": app.get("niches", []),
        "vertical": app.get("verticals", []),
        "platform": app.get("platforms", []),
        "feature": [f["name"] if isinstance(f, dict) else f for f in app.get("features", [])],
        "feature_verb": [f["verb"] for f in app.get("features", []) if isinstance(f, dict) and f.get("verb")],
        "goal": app.get("goals") or [GENERIC_FALLBACK["goal"]],
        "free_need": app.get("free_needs") or [GENERIC_FALLBACK["free_need"]],
    }
    keys = re.findall(r"\{(\w+)\}", t)
    if "job" in keys or "obstacle" in keys:
        out = []
        for j in jobs:
            if "obstacle" in keys and not j.get("obstacle"):
                continue
            tt = t.replace("{job}", j["job"]).replace("{obstacle}", j.get("obstacle", ""))
            out += expand_template(tt, app) if "{" in tt else [tt]
        return out[:6]
    if "competitor2" in keys:
        pairs = list(itertools.combinations(comps[:4], 2))
        out = []
        for a, b in pairs:
            tt = t.replace("{competitor}", a).replace("{competitor2}", b)
            out += expand_template(tt, app) if "{" in tt else [tt]
        return out[:4]
    choices = []
    for k in dict.fromkeys(keys):
        vals = pools.get(k)
        if not vals:
            return []
        choices.append([(k, v) for v in vals])
    out = []
    for combo in itertools.product(*choices):
        s = t
        for k, v in combo:
            s = s.replace("{" + k + "}", v)
        out.append(s)
    return out[:6]


def normalise(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()


def build(app: dict, top: int, has_api: bool, has_mcp: bool) -> list[dict]:
    niche_terms = [n.lower() for n in app.get("niches", []) + app.get("differentiators", [])]
    cands, seen = [], set()
    for intent, words, t in TEMPLATES:
        if intent == "stack" and "MCP" in t and not has_mcp and not app.get("track_stack_anyway"):
            continue
        if intent == "stack" and "API" in t and not has_api and not app.get("track_stack_anyway"):
            continue
        for text in expand_template(t, app):
            k = normalise(text)
            if k in seen:
                continue
            seen.add(k)
            score = INTENT_WEIGHT[intent] + (0.5 if words == "buyer" else 0)
            if any(n and n in text.lower() for n in niche_terms):
                score += 2
            cands.append({"text": text, "intent": intent, "words": words, "priority": round(score, 1),
                          "branded": intent == "branded"})
    for p in app.get("custom_prompts", []):
        p = dict(p)
        p.setdefault("intent", "job"); p.setdefault("words", "buyer"); p.setdefault("branded", False)
        p["priority"] = p.get("priority", INTENT_WEIGHT.get(p["intent"], 6) + 3)
        cands.append(p)

    branded = [c for c in cands if c["branded"]]
    disc = [c for c in cands if not c["branded"]]
    by_intent: dict[str, list[dict]] = {}
    for c in sorted(disc, key=lambda c: -c["priority"]):
        by_intent.setdefault(c["intent"], []).append(c)
    # Alternate category-word and buyer-word prompts inside each intent so both gaps get measured.
    for i, lst in by_intent.items():
        b = [c for c in lst if c["words"] == "buyer"]
        k = [c for c in lst if c["words"] != "buyer"]
        first, second = (b, k) if (b and (not k or b[0]["priority"] >= k[0]["priority"])) else (k, b)
        by_intent[i] = [x for pair in itertools.zip_longest(first, second) for x in pair if x]
    order = sorted(by_intent, key=lambda i: -INTENT_WEIGHT[i])
    picked: list[dict] = []
    while len(picked) < top and any(by_intent.values()):
        for i in order:
            if by_intent[i] and len(picked) < top:
                picked.append(by_intent[i].pop(0))
    counters: dict[str, int] = {}
    out = []
    for rank, c in enumerate(picked + branded[:4], 1):
        pre = ID_PREFIX.get(c["intent"], "x")
        counters[pre] = counters.get(pre, 0) + 1
        out.append({"id": c.get("id") or f"{pre}{counters[pre]:02d}", "rank": rank, **{k: c[k] for k in
                    ("text", "intent", "words", "priority", "branded")}, "targetPage": c.get("targetPage")})
    return out


def llm_expand(app: dict, n: int) -> list[dict]:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        sys.exit("--expand needs OPENROUTER_API_KEY")
    brief = {k: app.get(k) for k in ("category", "category_synonyms", "audiences", "jobs", "verticals",
                                      "platforms", "niches", "features")}
    prompt = (f"Write {n} questions real buyers would type into ChatGPT when they need a product like this, "
              "in their own casual words (lowercase ok, concrete constraints, no brand names, no marketing jargon). "
              "One per line, no numbering.\n\nProduct brief (do not mention any brand):\n" + json.dumps(brief))
    body = json.dumps({"model": app.get("expand_model", "openai/gpt-5-mini"),
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=body,
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    text = json.loads(urllib.request.urlopen(req, timeout=120).read())["choices"][0]["message"]["content"]
    lines = [re.sub(r"^[\s\-\*\d\.\)]+", "", l).strip() for l in text.splitlines()]
    return [{"text": l, "intent": "job", "words": "buyer", "source": "llm"} for l in lines if len(l) > 12][:n]


# ------------------------------------------------------------------ from-site

class Meta(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.desc, self.site, self.h1, self._t, self._h = "", "", "", "", False, False

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "title":
            self._t = True
        elif tag == "h1" and not self.h1:
            self._h = True
        elif tag == "meta":
            if a.get("name", "").lower() == "description":
                self.desc = a.get("content", "")
            if a.get("property") == "og:site_name":
                self.site = a.get("content", "")

    def handle_endtag(self, tag):
        self._t = self._t and tag != "title"
        self._h = self._h and tag != "h1"

    def handle_data(self, d):
        if self._t:
            self.title += d
        if self._h:
            self.h1 += d


def from_site(url: str) -> dict:
    url = url.rstrip("/")
    ua = {"User-Agent": "Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
    html = urllib.request.urlopen(urllib.request.Request(url + "/", headers=ua), timeout=20).read().decode("utf-8", "replace")
    m = Meta(); m.feed(html)
    llms = ""
    try:
        llms = urllib.request.urlopen(urllib.request.Request(url + "/llms.txt", headers=ua), timeout=20).read().decode("utf-8", "replace")[:1500]
    except Exception:
        pass
    host = re.sub(r"^https?://(www\.)?", "", url)
    brand = m.site or re.split(r"[|\-–:]", m.title)[-1].strip() or host.split(".")[0].title()
    return {
        "_from_site": {"title": " ".join(m.title.split()), "h1": " ".join(m.h1.split()), "description": m.desc,
                       "llms_txt_start": llms[:600]},
        "_instructions": "Fill every field from what buyers actually say. Delete this and _from_site when done.",
        "brand": brand, "domain": host, "aliases": [],
        "category": "FILL: the category name buyers use, e.g. 'AI voice generator'",
        "category_synonyms": ["FILL: other names for the category"],
        "competitors": ["FILL: 3-6 competitors buyers compare you with"],
        "audiences": ["FILL: plural audiences, e.g. 'online course creators'"],
        "jobs": [{"job": "FILL: task in buyer words, e.g. 'add narration to my videos'",
                  "obstacle": "FILL: e.g. 'recording my own voice'"}],
        "verticals": [], "platforms": [], "niches": [], "features": [],
        "goals": [], "free_needs": [], "has_api": False, "has_mcp": False,
        "year": date.today().year, "custom_prompts": [],
    }


# ----------------------------------------------------------------------- lint

def lint(path: str) -> int:
    cfg = json.load(open(path))
    prompts = cfg.get("prompts", [])
    brand_terms = [cfg.get("brand", ""), *cfg.get("aliases", []), cfg.get("domain", "").split(".")[0]]
    brand_terms = [b.lower() for b in brand_terms if b and len(b) > 2]
    errors, warns = [], []
    ids, texts = set(), {}
    for p in prompts:
        pid, t = p.get("id"), p.get("text", "")
        if not pid or pid in ids:
            errors.append(f"Missing or duplicate id: {pid}")
        ids.add(pid)
        if "{" in t or "FILL" in t:
            errors.append(f"{pid}: unfilled placeholder: {t}")
        names_brand = any(re.search(r"(?<![a-z0-9])" + re.escape(b) + r"(?![a-z0-9])", t.lower()) for b in brand_terms)
        if names_brand and not p.get("branded"):
            errors.append(f"{pid}: names the brand but isn't marked branded (inflates the score): {t}")
        if p.get("branded") and not names_brand:
            warns.append(f"{pid}: marked branded but doesn't name the brand")
        k = normalise(t)
        near = next((o for o, ot in texts.items() if ot == k or (len(k) > 20 and (k in ot or ot in k))), None)
        if near:
            warns.append(f"{pid}: duplicate or near-duplicate of {near}")
        texts[pid] = k
    disc = [p for p in prompts if not p.get("branded")]
    intents = {p.get("intent") for p in disc}
    for need in ("best", "alternatives", "vs", "persona", "job", "price"):
        if intents and None not in intents and need not in intents:
            warns.append(f"No '{need}' prompts (a high-weight buying decision)")
    words = [p.get("words") for p in disc if p.get("words")]
    if words:
        buyer = words.count("buyer") / len(words)
        if buyer < 0.3 or buyer > 0.8:
            warns.append(f"Buyer-words share is {buyer:.0%}; aim for 30-80% so both gaps are measurable")
    if len(disc) < 15:
        warns.append(f"Only {len(disc)} discovery prompts; 30-60 gives a stable rate")
    if not cfg.get("competitors"):
        warns.append("No competitors listed; brand share can't be computed")
    for e in errors:
        print("ERROR", e)
    for w in warns:
        print("WARN ", w)
    print(f"\n{len(prompts)} prompts ({len(disc)} discovery, {len(prompts) - len(disc)} branded); "
          f"{len(errors)} error(s), {len(warns)} warning(s).")
    return 1 if errors else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("app", nargs="?", help="Intake JSON (see templates/app.json)")
    ap.add_argument("--top", type=int, default=40, help="Number of discovery prompts to keep (default 40)")
    ap.add_argument("--expand", type=int, default=0, help="Add N buyer-voice prompts from an LLM via OpenRouter")
    ap.add_argument("--from-site", help="Draft an intake file from a live site")
    ap.add_argument("--lint", help="Lint a prompts file")
    ap.add_argument("--table", action="store_true", help="Print a readable table instead of JSON")
    args = ap.parse_args()

    if args.lint:
        return lint(args.lint)
    if args.from_site:
        print(json.dumps(from_site(args.from_site), indent=2))
        return 0
    if not args.app:
        ap.error("give an intake file, --from-site or --lint")
    app = json.load(open(args.app))
    missing = [k for k in ("brand", "domain", "category") if not app.get(k) or "FILL" in str(app.get(k))]
    if missing:
        sys.exit(f"Intake is missing: {', '.join(missing)}")
    if args.expand:
        app.setdefault("custom_prompts", []).extend(llm_expand(app, args.expand))
    prompts = build(app, args.top, bool(app.get("has_api")), bool(app.get("has_mcp")))
    if args.table:
        for p in prompts:
            print(f"{p['rank']:>3} {p['id']:4} {p['intent']:12} {p['words']:8} {p['priority']:>4}  {p['text']}")
        return 0
    print(json.dumps({
        "brand": app["brand"], "domain": app["domain"], "aliases": app.get("aliases", []),
        "competitors": app.get("competitors", []), "generated": date.today().isoformat(),
        "notes": "Discovery prompts never name the brand; branded prompts are an accuracy check. "
                 "Keep ids stable across runs; retire prompts instead of rewording them.",
        "prompts": prompts,
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
