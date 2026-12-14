#!/usr/bin/env python3
"""Live SEO + AEO audit of a public website. Standard library only.

Checks:
  * robots.txt: AI crawler access, the named-group trap (a bot that finds its own
    group ignores `User-agent: *`), content signals, Sitemap declaration
  * llms.txt: status, content type, size (<= 20,000 bytes), Markdown-link format,
    images, query strings, /.well-known/llms.txt redirect
  * host canonicalisation: http/https x www/apex resolve to one host in one hop
  * homepage as an AI user agent (markdown rewrite, no noindex)
  * sitemap sweep (up to --limit URLs, Googlebot UA): status, redirects, noindex
    (meta + X-Robots-Tag), canonical, title/description length, H1 count,
    number of FAQPage JSON-LD blocks, duplicate titles

Usage:
  python3 site_audit.py https://www.example.com [--limit 200] [--json out.json]

Exit code 1 when any ERROR is found.
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

GOOGLEBOT = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
GPTBOT = "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.2; +https://openai.com/gptbot"
BROWSER = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

AI_BOTS = [
    "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot",
    "Claude-User", "PerplexityBot", "Perplexity-User", "Google-Extended",
    "Applebot", "Applebot-Extended", "Amazonbot", "Bytespider", "CCBot",
    "Meta-ExternalAgent", "DuckAssistBot", "MistralAI-User",
]
SEARCH_BOTS = ["Googlebot", "Bingbot"]

TITLE_MAX, DESC_MAX = 60, 160
LLMS_MAX_BYTES = 20_000

findings: list[dict] = []


def add(level: str, area: str, msg: str, url: str | None = None) -> None:
    findings.append({"level": level, "area": area, "message": msg, "url": url})


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):  # noqa: D401
        return None


_opener_noredir = urllib.request.build_opener(NoRedirect)
_opener = urllib.request.build_opener()


def fetch(url: str, ua: str = BROWSER, follow: bool = True, timeout: int = 20, max_bytes: int = 3_000_000):
    """Return (status, headers(dict lower), body(bytes), final_url). Never raises."""
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "*/*", "Accept-Encoding": "gzip"})
    opener = _opener if follow else _opener_noredir
    try:
        with opener.open(req, timeout=timeout) as r:
            body = r.read(max_bytes)
            hdrs = {k.lower(): v for k, v in r.headers.items()}
            if hdrs.get("content-encoding") == "gzip":
                try:
                    body = gzip.decompress(body)
                except OSError:
                    pass
            return r.status, hdrs, body, r.geturl()
    except urllib.error.HTTPError as e:
        hdrs = {k.lower(): v for k, v in (e.headers or {}).items()}
        try:
            body = e.read(max_bytes)
        except Exception:
            body = b""
        return e.code, hdrs, body, url
    except Exception as e:  # network error
        return 0, {}, str(e).encode(), url


# ---------------------------------------------------------------- robots.txt

def parse_robots(text: str) -> list[dict]:
    """Group-aware parse: consecutive User-agent lines share one rule group."""
    groups: list[dict] = []
    cur = None
    last_was_ua = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = [p.strip() for p in line.split(":", 1)]
        key = key.lower()
        if key == "user-agent":
            if cur is None or not last_was_ua:
                cur = {"agents": [], "rules": []}
                groups.append(cur)
            cur["agents"].append(val)
            last_was_ua = True
        else:
            last_was_ua = False
            if cur is not None:
                cur["rules"].append((key, val))
    return groups


def group_for(groups: list[dict], bot: str) -> dict | None:
    b = bot.lower()
    named = [g for g in groups if any(a.lower() != "*" and a.lower() in b for a in g["agents"])]
    if named:
        return max(named, key=lambda g: max(len(a) for a in g["agents"] if a.lower() in b))
    star = [g for g in groups if any(a == "*" for a in g["agents"])]
    return star[0] if star else None


def blocks_root(group: dict | None) -> bool:
    if not group:
        return False
    disallow_root = any(k == "disallow" and v == "/" for k, v in group["rules"])
    allow_root = any(k == "allow" and v == "/" for k, v in group["rules"])
    return disallow_root and not allow_root


def audit_robots(base: str) -> list[str]:
    status, hdrs, body, _ = fetch(base + "/robots.txt")
    if status != 200:
        add("ERROR", "robots", f"/robots.txt returned {status}")
        return []
    text = body.decode("utf-8", "replace")
    groups = parse_robots(text)
    star = next((g for g in groups if "*" in g["agents"]), None)
    star_rules = set(star["rules"]) if star else set()

    for bot in SEARCH_BOTS + AI_BOTS:
        g = group_for(groups, bot)
        if blocks_root(g):
            add("ERROR" if bot in SEARCH_BOTS else "WARN", "robots", f"{bot} is blocked from the whole site")

    # Named-group trap: rules in * that a named group silently drops.
    star_extra = {r for r in star_rules if r[0] in ("disallow", "content-signal")}
    dropped: dict[tuple, list[str]] = defaultdict(list)
    for g in groups:
        if "*" in g["agents"]:
            continue
        missing = star_extra - set(g["rules"])
        for rule in missing:
            dropped[rule] += g["agents"]
    for (k, v), bots in sorted(dropped.items()):
        shown = ", ".join(bots[:8]) + (f" and {len(bots) - 8} more" if len(bots) > 8 else "")
        add("ERROR", "robots",
            f"'{k}: {v}' is under 'User-agent: *' but missing from {len(bots)} named group(s): {shown}. "
            "A bot that finds its own group ignores '*', so these bots never see this rule.")

    if not re.search(r"(?im)^\s*content-signal\s*:", text):
        add("WARN", "robots", "No Content-Signal line (e.g. 'Content-Signal: search=yes, ai-input=yes, ai-train=no')")
    sitemaps = re.findall(r"(?im)^\s*sitemap\s*:\s*(\S+)", text)
    if not sitemaps:
        add("WARN", "robots", "No 'Sitemap:' declared")
    add("INFO", "robots", f"{len(groups)} group(s); sitemaps declared: {len(sitemaps)}")
    return sitemaps


# ------------------------------------------------------------------ llms.txt

def audit_llms(base: str) -> None:
    status, hdrs, body, _ = fetch(base + "/llms.txt")
    if status != 200:
        add("WARN", "llms", f"/llms.txt returned {status}")
        return
    ctype = hdrs.get("content-type", "")
    if "text/plain" not in ctype and "text/markdown" not in ctype:
        add("WARN", "llms", f"/llms.txt content-type is '{ctype}' (expected text/plain)")
    if "noindex" not in hdrs.get("x-robots-tag", ""):
        add("INFO", "llms", "/llms.txt has no 'X-Robots-Tag: noindex' (recommended: it is a machine index)")
    size = len(body)
    if size > LLMS_MAX_BYTES:
        add("WARN", "llms", f"/llms.txt is {size:,} bytes (> {LLMS_MAX_BYTES:,}); move detail to /llms-full.txt")
    text = body.decode("utf-8", "replace")
    if "![" in text:
        add("WARN", "llms", "/llms.txt contains Markdown images")
    bare = [l for l in text.splitlines() if re.match(r"^\s*[-*]?\s*[^\[\]()]{2,80}:\s*https?://\S+\s*$", l)]
    if bare:
        add("WARN", "llms", f"{len(bare)} bare 'title: url' line(s); use [Title](url). e.g. {bare[0].strip()[:90]}")
    links = re.findall(r"\]\((https?://[^)\s]+)\)", text)
    q = [u for u in links if "?" in u or "#" in u]
    if q:
        add("WARN", "llms", f"{len(q)} link(s) with query strings/fragments, e.g. {q[0]}")
    add("INFO", "llms", f"/llms.txt OK: {size:,} bytes, {len(links)} Markdown links")

    s2, h2, _, final = fetch(base + "/.well-known/llms.txt", follow=False)
    if s2 in (301, 302, 307, 308):
        add("INFO", "llms", f"/.well-known/llms.txt redirects ({s2}) to {h2.get('location')}")
    elif s2 == 200:
        add("INFO", "llms", "/.well-known/llms.txt served directly")
    else:
        add("INFO", "llms", f"/.well-known/llms.txt returned {s2} (optional: redirect it to /llms.txt)")


# --------------------------------------------------------------- hosts / AI UA

def audit_hosts(base: str) -> None:
    p = urllib.parse.urlparse(base)
    host = p.netloc
    apex = host[4:] if host.startswith("www.") else host
    variants = {f"{s}://{h}/" for s in ("http", "https") for h in (apex, "www." + apex)}
    canonical = base.rstrip("/") + "/"
    for v in sorted(variants):
        if v == canonical:
            continue
        hops, url = 0, v
        while hops < 5:
            st, hd, _, _ = fetch(url, follow=False)
            if st in (301, 302, 307, 308) and hd.get("location"):
                url = urllib.parse.urljoin(url, hd["location"])
                hops += 1
                if st in (302, 307):
                    add("WARN", "hosts", f"{v} uses a temporary {st} redirect")
                continue
            break
        if st == 0:
            add("WARN", "hosts", f"{v} unreachable")
        elif url.rstrip("/") + "/" != canonical:
            add("ERROR", "hosts", f"{v} ends at {url} (status {st}), not the canonical host")
        elif hops > 1:
            add("WARN", "hosts", f"{v} takes {hops} hops to reach {canonical} (make it one 301)")


def audit_ai_homepage(base: str) -> None:
    st, hd, body, _ = fetch(base + "/", ua=GPTBOT)
    if st != 200:
        add("ERROR", "ai-ua", f"Homepage returned {st} to GPTBot user agent")
        return
    if "noindex" in hd.get("x-robots-tag", "").lower():
        add("WARN", "ai-ua", "Homepage sends X-Robots-Tag noindex to GPTBot")
    ctype = hd.get("content-type", "")
    add("INFO", "ai-ua", f"Homepage for GPTBot: {st}, content-type {ctype or 'n/a'}"
        + (" (markdown rewrite present)" if "markdown" in ctype else ""))


# ------------------------------------------------------------------- sitemap

def sitemap_urls(urls: list[str], cap: int) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    queue = list(urls)
    while queue and len(out) < cap:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        st, _, body, _ = fetch(sm, ua=GOOGLEBOT)
        if st != 200:
            add("ERROR", "sitemap", f"Sitemap {sm} returned {st}")
            continue
        try:
            root = ET.fromstring(body)
        except ET.ParseError as e:
            add("ERROR", "sitemap", f"Sitemap {sm} is not valid XML: {e}")
            continue
        ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        if root.tag.endswith("sitemapindex"):
            queue += [e.text.strip() for e in root.iter(ns + "loc") if e.text]
        else:
            for e in root.iter(ns + "loc"):
                if e.text and len(out) < cap:
                    out.append(e.text.strip())
    return out


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.desc, self.canonical, self.robots = "", None, None, ""
        self.h1 = 0
        self._in_title = False
        self._in_ld = False
        self.ld_blocks: list[str] = []
        self._buf = ""

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "title":
            self._in_title = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "meta":
            name = a.get("name", "").lower()
            if name == "description" and self.desc is None:
                self.desc = a.get("content", "")
            elif name in ("robots", "googlebot"):
                self.robots += " " + a.get("content", "").lower()
        elif tag == "link" and "canonical" in a.get("rel", "").lower().split():
            self.canonical = a.get("href")
        elif tag == "script" and "ld+json" in a.get("type", ""):
            self._in_ld, self._buf = True, ""

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "script" and self._in_ld:
            self.ld_blocks.append(self._buf)
            self._in_ld = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif self._in_ld:
            self._buf += data


def count_types(obj, target: str) -> int:
    n = 0
    if isinstance(obj, dict):
        t = obj.get("@type")
        if t == target or (isinstance(t, list) and target in t):
            n += 1
        for v in obj.values():
            n += count_types(v, target)
    elif isinstance(obj, list):
        for v in obj:
            n += count_types(v, target)
    return n


def check_page(url: str) -> dict:
    st, hd, body, final = fetch(url, ua=GOOGLEBOT, follow=False)
    rec = {"url": url, "status": st}
    if st in (301, 302, 307, 308):
        rec["redirect"] = hd.get("location")
        return rec
    if st != 200:
        return rec
    p = PageParser()
    try:
        p.feed(body.decode("utf-8", "replace"))
    except Exception:
        pass
    faq = 0
    for b in p.ld_blocks:
        try:
            faq += count_types(json.loads(b), "FAQPage")
        except Exception:
            rec["bad_jsonld"] = True
    rec.update(
        title=" ".join(p.title.split()), desc=p.desc, canonical=p.canonical,
        noindex=("noindex" in p.robots) or ("noindex" in hd.get("x-robots-tag", "").lower()),
        h1=p.h1, faq=faq,
    )
    return rec


def audit_pages(urls: list[str], base_host: str) -> None:
    with ThreadPoolExecutor(max_workers=8) as ex:
        recs = list(ex.map(check_page, urls))
    titles = Counter(r.get("title") for r in recs if r.get("title"))
    counts = defaultdict(int)
    for r in recs:
        u = r["url"]
        if urllib.parse.urlparse(u).netloc != base_host:
            add("WARN", "sitemap", f"Sitemap URL on another host: {u}", u)
        if r["status"] in (301, 302, 307, 308):
            add("ERROR", "page", f"In sitemap but redirects ({r['status']}) to {r.get('redirect')}", u); counts["redirect"] += 1; continue
        if r["status"] != 200:
            add("ERROR", "page", f"In sitemap but returns {r['status']}", u); counts["non200"] += 1; continue
        if r.get("noindex"):
            add("ERROR", "page", "In sitemap but noindex", u); counts["noindex"] += 1
        can = r.get("canonical")
        if not can:
            add("WARN", "page", "No canonical", u); counts["nocanon"] += 1
        elif urllib.parse.urljoin(u, can).rstrip("/") != u.rstrip("/"):
            add("WARN", "page", f"Canonical points elsewhere: {can}", u); counts["xcanon"] += 1
        t = r.get("title") or ""
        if not t:
            add("ERROR", "page", "Missing <title>", u)
        elif len(t) > TITLE_MAX:
            add("WARN", "page", f"Title {len(t)} chars (> {TITLE_MAX}): {t[:80]}", u); counts["longtitle"] += 1
        if t and titles[t] > 1:
            add("WARN", "page", f"Duplicate title shared by {titles[t]} URLs: {t[:70]}", u)
        d = r.get("desc")
        if not d:
            add("WARN", "page", "Missing meta description", u); counts["nodesc"] += 1
        elif len(d) > DESC_MAX:
            add("WARN", "page", f"Description {len(d)} chars (> {DESC_MAX})", u); counts["longdesc"] += 1
        elif d.rstrip().endswith(("...", "…")):
            add("WARN", "page", "Description ends in an ellipsis (truncated paste?)", u)
        if r.get("h1") != 1:
            add("WARN", "page", f"{r.get('h1')} H1 elements (expected 1)", u); counts["h1"] += 1
        if r.get("faq", 0) > 1:
            add("ERROR", "page", f"{r['faq']} FAQPage schema blocks (max 1 per URL)", u)
        if r.get("bad_jsonld"):
            add("WARN", "page", "Unparseable JSON-LD block", u)
    add("INFO", "sitemap", f"Checked {len(recs)} URL(s): " + (", ".join(f"{k}={v}" for k, v in counts.items()) or "no page issues"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site", help="Canonical origin, e.g. https://www.example.com")
    ap.add_argument("--limit", type=int, default=200, help="Max sitemap URLs to fetch (default 200)")
    ap.add_argument("--json", help="Write findings to this JSON file")
    ap.add_argument("--skip-pages", action="store_true", help="Skip the sitemap page sweep")
    args = ap.parse_args()

    base = args.site.rstrip("/")
    if not base.startswith("http"):
        base = "https://" + base
    host = urllib.parse.urlparse(base).netloc

    sitemaps = audit_robots(base)
    audit_llms(base)
    audit_hosts(base)
    audit_ai_homepage(base)
    if not args.skip_pages:
        urls = sitemap_urls(sitemaps or [base + "/sitemap.xml"], args.limit)
        if urls:
            audit_pages(urls, host)
        else:
            add("ERROR", "sitemap", "No URLs found in sitemap")

    order = {"ERROR": 0, "WARN": 1, "INFO": 2}
    findings.sort(key=lambda f: (order[f["level"]], f["area"]))
    for f in findings:
        loc = f" [{f['url']}]" if f["url"] else ""
        print(f"{f['level']:5} {f['area']:8} {f['message']}{loc}")
    n = Counter(f["level"] for f in findings)
    print(f"\nSummary: {n['ERROR']} error(s), {n['WARN']} warning(s), {n['INFO']} info")
    if args.json:
        with open(args.json, "w") as fh:
            json.dump(findings, fh, indent=2)
    return 1 if n["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
