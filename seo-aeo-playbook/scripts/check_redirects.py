#!/usr/bin/env python3
"""Validate a redirect map before (and after) it ships. Standard library only.

Map format: JSON list of {"source": "/old", "destination": "/new"} objects
(see templates/redirects.json). Extra keys are ignored. A CSV with
source,destination columns also works.

Static checks (always):
  1. duplicate sources
  2. chains (a destination is also a source)
  3. loops (direct or transitive)
  4. destinations are site-relative paths ("/...") unless --allow-external
  5. path-prefix conflicts (a source starts with another entry's destination + "/")

Optional:
  --links FILE   newline-separated internal links/paths found in your code or CMS;
                 fails if any points at a redirect source
  --sitemap URL  fails if the sitemap lists a redirect source
  --base URL     live check: each source answers 301/308 in ONE hop to its
                 destination, and the destination returns 200

Usage:
  python3 check_redirects.py redirects.json --base https://www.example.com
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

UA = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


opener = urllib.request.build_opener(NoRedirect)


def head(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="GET")
    try:
        with opener.open(req, timeout=20) as r:
            return r.status, r.headers.get("Location")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location") if e.headers else None
    except Exception:
        return 0, None


def norm(p: str) -> str:
    p = urllib.parse.urlparse(p).path if p.startswith("http") else p
    return p.rstrip("/") or "/"


def load(path: str) -> list[dict]:
    if path.endswith(".csv"):
        with open(path, newline="") as fh:
            return [{"source": r["source"], "destination": r["destination"]} for r in csv.DictReader(fh)]
    with open(path) as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        data = data.get("redirects", [])
    return data


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("map")
    ap.add_argument("--base", help="Live origin to verify against")
    ap.add_argument("--links", help="File of internal links to check against sources")
    ap.add_argument("--sitemap", help="Sitemap URL to check against sources")
    ap.add_argument("--allow-external", action="store_true")
    args = ap.parse_args()

    entries = load(args.map)
    errors: list[str] = []
    sources: dict[str, str] = {}
    for e in entries:
        s, d = e.get("source", ""), e.get("destination", "")
        if not s or not d:
            errors.append(f"Entry missing source/destination: {e}")
            continue
        if not d.startswith("/") and not args.allow_external:
            errors.append(f"External or relative destination: {s} -> {d}")
        ns = norm(s)
        if ns in sources:
            errors.append(f"Duplicate source: {s}")
        sources[ns] = d

    for s, d in sources.items():
        nd = norm(d)
        if nd == s:
            errors.append(f"Self-redirect: {s}")
        elif nd in sources:
            seen, cur = [s], nd
            while cur in sources and cur not in seen:
                seen.append(cur)
                cur = norm(sources[cur])
            if cur in seen:
                errors.append(f"Loop: {' -> '.join(seen + [cur])}")
            else:
                errors.append(f"Chain: {' -> '.join(seen + [cur])} (point {s} straight at {cur})")
    dests = {norm(d) for d in sources.values()}
    for s in sources:
        for d in dests:
            if d != "/" and s.startswith(d + "/"):
                errors.append(f"Prefix conflict: source {s} sits under destination {d}")

    if args.links:
        with open(args.links) as fh:
            for line in fh:
                l = line.strip()
                if l and norm(l) in sources:
                    errors.append(f"Internal link points at a redirect source: {l}")

    if args.sitemap:
        try:
            body = urllib.request.urlopen(urllib.request.Request(args.sitemap, headers={"User-Agent": UA}), timeout=30).read()
            for loc in ET.fromstring(body).iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc"):
                if loc.text and norm(loc.text.strip()) in sources:
                    errors.append(f"Sitemap lists a redirect source: {loc.text.strip()}")
        except Exception as e:
            print(f"WARN  could not read sitemap: {e}")

    if args.base:
        base = args.base.rstrip("/")
        for s, d in sources.items():
            st, loc = head(base + s)
            if st not in (301, 308):
                errors.append(f"LIVE {s}: expected 301/308, got {st}" + (" (temporary)" if st in (302, 307) else ""))
                continue
            target = norm(urllib.parse.urljoin(base + s, loc or ""))
            if target != norm(d):
                errors.append(f"LIVE {s}: redirects to {loc}, map says {d}")
                continue
            st2, _ = head(urllib.parse.urljoin(base + "/", d.lstrip("/")) if d.startswith("/") else d)
            if st2 != 200:
                errors.append(f"LIVE {s} -> {d}: destination returns {st2} (must be a terminal 200)")

    for e in errors:
        print("ERROR", e)
    print(f"\n{len(sources)} redirect(s) checked, {len(errors)} error(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
