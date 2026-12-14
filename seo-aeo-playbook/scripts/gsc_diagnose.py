#!/usr/bin/env python3
"""Diagnose a Google Search Console Performance export. Standard library only.

Input: the folder or .zip you get from Search Console > Performance > Export >
CSV (Chart.csv, Queries.csv, Pages.csv, Countries.csv, Devices.csv, Filters.csv).

What it does:
  * reports the search type from Filters.csv and the real date range
  * drops incomplete trailing days (--lag, default 3) and only compares FULL weeks,
    so a two-day "week" can never look like a collapse
  * 7-day rolling clicks / impressions / CTR / impression-weighted position
  * compares the last N full weeks with the N before (--weeks, default 2)
  * finds the largest drop window and classifies it:
      CLIFF  = most of the loss lands in 1-2 days  -> look for de-indexing/breakage
      SLOPE  = loss spread over a week or more, position worsening -> re-ranking
  * concentration: share of impressions vs clicks held by the top pages
  * zero-click page-1 pages (position <= 10, >= --min-impr impressions, 0 clicks)
  * brand share of clicks when --brand is given

Usage:
  python3 gsc_diagnose.py ~/Downloads/example.com-Performance-on-Search-2026-12-01.zip
  python3 gsc_diagnose.py export_dir --brand "acme,acme app" --weeks 4
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import sys
import zipfile
from datetime import date, timedelta


def load_tables(path: str) -> dict[str, list[dict]]:
    tables: dict[str, list[dict]] = {}

    def add(name: str, text: str) -> None:
        key = os.path.splitext(os.path.basename(name))[0].lower()
        tables[key] = list(csv.DictReader(io.StringIO(text.lstrip("﻿"))))

    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if n.lower().endswith(".csv"):
                    add(n, z.read(n).decode("utf-8", "replace"))
    elif os.path.isdir(path):
        for n in os.listdir(path):
            if n.lower().endswith(".csv"):
                with open(os.path.join(path, n), encoding="utf-8", errors="replace") as fh:
                    add(n, fh.read())
    else:
        sys.exit(f"Not a folder or zip: {path}")
    return tables


def num(v: str) -> float:
    v = (v or "").strip().replace(",", "").rstrip("%")
    try:
        return float(v)
    except ValueError:
        return 0.0


def col(row: dict, *names: str) -> str:
    for k in row:
        if k.strip().lower() in names:
            return row[k]
    return ""


def daily(chart: list[dict]) -> list[dict]:
    out = []
    for r in chart:
        d = col(r, "date")
        if not d:
            continue
        out.append({
            "date": date.fromisoformat(d.strip()),
            "clicks": num(col(r, "clicks")),
            "impr": num(col(r, "impressions")),
            "pos": num(col(r, "position")),
        })
    return sorted(out, key=lambda x: x["date"])


def agg(rows: list[dict]) -> dict:
    c = sum(r["clicks"] for r in rows)
    i = sum(r["impr"] for r in rows)
    pos = (sum(r["pos"] * r["impr"] for r in rows) / i) if i else 0
    return {"clicks": c, "impr": i, "ctr": (c / i * 100) if i else 0, "pos": pos, "days": len(rows)}


def fmt(a: dict) -> str:
    return (f"{a['clicks']:>9,.0f} clicks  {a['impr']:>11,.0f} impr  "
            f"CTR {a['ctr']:5.2f}%  pos {a['pos']:5.1f}  ({a['days']}d)")


def pct(a: float, b: float) -> str:
    return "n/a" if not b else f"{(a - b) / b * 100:+.1f}%"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", help="GSC export folder or .zip")
    ap.add_argument("--lag", type=int, default=3, help="Trailing days to treat as incomplete (default 3)")
    ap.add_argument("--weeks", type=int, default=2, help="Full weeks per comparison window (default 2)")
    ap.add_argument("--min-impr", type=int, default=500, help="Impression floor for zero-click pages (default 500)")
    ap.add_argument("--brand", help="Comma-separated brand terms to split branded clicks")
    ap.add_argument("--export-date", help="YYYY-MM-DD the export was taken (default: last date in Chart.csv + 1)")
    args = ap.parse_args()

    t = load_tables(args.export)
    if "filters" in t:
        print("Filters:", "; ".join(f"{col(r, 'filter')}={col(r, 'value')}" for r in t["filters"]))
    chart = t.get("chart") or t.get("dates")
    if not chart:
        sys.exit("No Chart.csv in export")
    days = daily(chart)
    if not days:
        sys.exit("Chart.csv has no rows")

    first, last = days[0]["date"], days[-1]["date"]
    export_day = date.fromisoformat(args.export_date) if args.export_date else last + timedelta(days=1)
    cutoff = export_day - timedelta(days=args.lag)
    complete = [d for d in days if d["date"] < cutoff]
    dropped = len(days) - len(complete)
    print(f"Range in export: {first} -> {last} ({len(days)} days). "
          f"Treating {dropped} trailing day(s) as incomplete; last complete day {complete[-1]['date'] if complete else 'n/a'}.")

    # Full ISO-style weeks ending on the last complete day.
    if len(complete) >= 7 * args.weeks * 2:
        end = len(complete)
        w = 7 * args.weeks
        recent, prior = complete[end - w:end], complete[end - 2 * w:end - w]
        print(f"\nLast {args.weeks} full week(s) vs the {args.weeks} before:")
        a, b = agg(recent), agg(prior)
        print("  recent ", fmt(a), f"  [{recent[0]['date']} -> {recent[-1]['date']}]")
        print("  prior  ", fmt(b), f"  [{prior[0]['date']} -> {prior[-1]['date']}]")
        print(f"  change: clicks {pct(a['clicks'], b['clicks'])}, impressions {pct(a['impr'], b['impr'])}, "
              f"position {a['pos'] - b['pos']:+.1f} (higher = worse)")

    # Weekly table
    print("\nWeekly (full weeks only, newest last):")
    full_weeks = len(complete) // 7
    start = len(complete) - full_weeks * 7
    for k in range(max(0, full_weeks - 12), full_weeks):
        wk = complete[start + 7 * k:start + 7 * (k + 1)]
        print(f"  {wk[0]['date']}  " + fmt(agg(wk)))

    # Largest drop: compare each 7-day window to the 7 days before it.
    worst = None
    for i in range(14, len(complete) + 1):
        cur, prev = agg(complete[i - 7:i]), agg(complete[i - 14:i - 7])
        if prev["impr"] and (worst is None or cur["impr"] / prev["impr"] < worst[0]):
            worst = (cur["impr"] / prev["impr"], i, cur, prev)
    if worst and worst[0] < 0.8:
        ratio, i, cur, prev = worst
        window = complete[i - 8:i]  # day before window + 7 days
        steps = [window[j]["impr"] - window[j + 1]["impr"] for j in range(len(window) - 1)]
        loss = sum(s for s in steps if s > 0) or 1
        top2 = sum(sorted((s for s in steps if s > 0), reverse=True)[:2]) / loss
        kind = "CLIFF" if top2 >= 0.7 else "SLOPE"
        print(f"\nLargest 7-day drop: impressions {(ratio - 1) * 100:+.0f}% "
              f"({complete[i - 7]['date']} -> {complete[i - 1]['date']}), "
              f"clicks {pct(cur['clicks'], prev['clicks'])}, position {prev['pos']:.1f} -> {cur['pos']:.1f}")
        print(f"  Shape: {kind} ({top2 * 100:.0f}% of the decline in the two worst days).")
        if kind == "CLIFF":
            print("  -> Look for de-indexing or breakage: noindex, robots, canonicals, 404s/5xx, redirects, deploys that day.")
        else:
            print("  -> Looks like re-ranking: check core-update timing and whether a competitor's same section moved.")
        if abs((cur["ctr"] - prev["ctr"])) < 0.15 * max(prev["ctr"], 0.01):
            print("  CTR held steady: pages still shown still convert; visibility fell.")
    else:
        print("\nNo 7-day window lost more than 20% of impressions.")

    pages = t.get("pages")
    if pages:
        rows = [{"page": col(r, "top pages", "page"), "clicks": num(col(r, "clicks")),
                 "impr": num(col(r, "impressions")), "pos": num(col(r, "position"))} for r in pages]
        ti = sum(r["impr"] for r in rows) or 1
        tc = sum(r["clicks"] for r in rows) or 1
        top = sorted(rows, key=lambda r: -r["impr"])[:10]
        si, sc = sum(r["impr"] for r in top) / ti, sum(r["clicks"] for r in top) / tc
        print(f"\nConcentration: top 10 pages by impressions hold {si * 100:.0f}% of impressions and {sc * 100:.0f}% of clicks.")
        if si - sc > 0.25:
            print("  -> Impressions are dominated by low-CTR inventory (often AI-surface or navigational queries).")
            print("     Impression swings there say little about traffic; judge on clicks.")
        zc = [r for r in rows if r["pos"] and r["pos"] <= 10 and r["impr"] >= args.min_impr and r["clicks"] == 0]
        if zc:
            print(f"\nPage-1 pages with >= {args.min_impr} impressions and 0 clicks ({len(zc)}):")
            for r in sorted(zc, key=lambda r: -r["impr"])[:15]:
                print(f"  pos {r['pos']:4.1f}  {r['impr']:>9,.0f} impr  {r['page']}")
            print("  -> Check whether the SERP answers the query itself (low clicks-per-search) before rewriting.")

    q = t.get("queries")
    if q and args.brand:
        terms = [s.strip().lower() for s in args.brand.split(",") if s.strip()]
        rows = [(col(r, "top queries", "query").lower(), num(col(r, "clicks"))) for r in q]
        total = sum(c for _, c in rows) or 1
        branded = sum(c for qq, c in rows if any(b in qq for b in terms))
        print(f"\nBranded clicks (in the exported queries): {branded:,.0f} of {total:,.0f} ({branded / total * 100:.0f}%).")
        print("  Note: the query table is capped at 1,000 rows and omits anonymised queries.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
