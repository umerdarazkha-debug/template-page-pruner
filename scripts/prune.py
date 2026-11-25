#!/usr/bin/env python3
"""Recommend KEEP / ENRICH / MERGE / NOINDEX for templated pages.

Usage:
  uv run --python 3.12 scripts/prune.py --crawl internal_html.csv
      (--text-dir DIR | --text-column "Body Text")
      (--gsc-before before.csv --gsc-after after.csv | --gsc compare.csv)
      [--group-depth 1 | --group-regex REGEX] [--shingle 5] [--dup-threshold 0.6]
      [--boilerplate-pct 0.6] [--keep-unique 0.5] [--min-words 300] [--min-impressions 100]
      [--out report.md] [--json out.json]
"""
import argparse, csv, json, math, os, re, sys
from collections import defaultdict
from urllib.parse import urlparse

ALIASES = {
    "url": ["address", "url", "page", "top pages"],
    "index": ["indexability", "indexable"],
    "index_status": ["indexability status"],
    "words": ["word count", "words"],
    "status": ["status code", "status"],
    "ctype": ["content type"],
}
LABEL = re.compile(r"(?<![A-Za-z])([A-Z][A-Za-z]{2,24}(?: [A-Za-z]{2,24}){0,2}):")


def norm(h):
    return re.sub(r"\s+", " ", h.strip().lstrip("﻿").lower())


def nurl(u):
    u = u.strip()
    if "://" not in u:
        u = "https://" + u.lstrip("/")
    p = urlparse(u)
    h = (p.hostname or "").lower()
    h = h[4:] if h.startswith("www.") else h
    path = p.path or "/"
    if len(path) > 1:
        path = path.rstrip("/") or "/"
    return h + path


def slug(u):
    p = urlparse(u)
    return re.sub(r"[^A-Za-z0-9.]+", "_", (p.netloc + p.path).strip("/"))


def num(s):
    s = str(s or "").strip().replace(",", "").replace("%", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def read_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def load_gsc(a):
    """Return {nurl: (clicks_b, impr_b, clicks_a, impr_a)}."""
    out = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    def simple(path, off):
        rows = read_rows(path)
        nh = {norm(k): k for k in rows[0]}
        pg = next((nh[k] for k in ("page", "pages", "top pages", "url", "landing page") if k in nh), None)
        cl, im = nh.get("clicks"), nh.get("impressions")
        if not (pg and cl and im):
            sys.exit("ERROR: %s needs Page, Clicks, Impressions columns. Found %s" % (path, list(rows[0])))
        for r in rows:
            o = out[nurl(r[pg])]
            o[off] += num(r[cl]); o[off + 1] += num(r[im])
    if a.gsc_before and a.gsc_after:
        simple(a.gsc_before, 0); simple(a.gsc_after, 2)
    elif a.gsc:
        rows = read_rows(a.gsc)
        heads = list(rows[0])
        pat = re.compile(r"^(.*?)\s+(clicks|impressions)$", re.I)
        periods = []
        for h in heads:
            m = pat.match(h.strip())
            if m and m.group(1) not in periods:
                periods.append(m.group(1))
        if len(periods) != 2:
            sys.exit("ERROR: compare export needs two periods in headers like 'Last 3 months Clicks'. Found %s" % heads)
        pg = heads[0]
        # first period listed is the more recent one in Search Console compare exports
        after, before = periods
        for r in rows:
            o = out[nurl(r[pg])]
            o[0] += num(r.get(before + " Clicks") or r.get(before + " clicks")); o[1] += num(r.get(before + " Impressions") or r.get(before + " impressions"))
            o[2] += num(r.get(after + " Clicks") or r.get(after + " clicks")); o[3] += num(r.get(after + " Impressions") or r.get(after + " impressions"))
    else:
        sys.exit("ERROR: give --gsc-before and --gsc-after, or --gsc with a compare export.")
    return out


def tokens(t):
    return [w for w in (x.strip(".,;:!?()[]\"'").lower() for x in t.split()) if w]


def shingles(toks, k):
    return {" ".join(toks[i:i + k]) for i in range(max(0, len(toks) - k + 1))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--crawl", required=True)
    ap.add_argument("--text-dir"); ap.add_argument("--text-column")
    ap.add_argument("--gsc-before"); ap.add_argument("--gsc-after"); ap.add_argument("--gsc")
    ap.add_argument("--group-depth", type=int, default=1)
    ap.add_argument("--group-regex")
    ap.add_argument("--shingle", type=int, default=5)
    ap.add_argument("--dup-threshold", type=float, default=0.6)
    ap.add_argument("--boilerplate-pct", type=float, default=0.6)
    ap.add_argument("--keep-unique", type=float, default=0.5)
    ap.add_argument("--min-words", type=int, default=300)
    ap.add_argument("--min-impressions", type=float, default=100)
    ap.add_argument("--out"); ap.add_argument("--json")
    a = ap.parse_args()

    rows = read_rows(a.crawl)
    if not rows:
        sys.exit("ERROR: empty crawl file")
    nh = {norm(k): k for k in rows[0]}
    m = {k: next((nh[n] for n in names if n in nh), None) for k, names in ALIASES.items()}
    if not m["url"]:
        sys.exit("ERROR: crawl file needs an Address column. Found %s" % list(rows[0]))
    if not m["index"]:
        sys.exit("ERROR: crawl file needs an Indexability column (Screaming Frog Internal tab).")
    gsc = load_gsc(a)

    pages = []
    for r in rows:
        url = r[m["url"]].strip()
        ct = (r.get(m["ctype"]) or "text/html") if m["ctype"] else "text/html"
        st = int(num(r.get(m["status"]) or 200)) if m["status"] else 200
        if "html" not in ct.lower() or st != 200:
            continue
        if a.text_column:
            if a.text_column not in r:
                sys.exit("ERROR: text column '%s' not in crawl file." % a.text_column)
            text = r[a.text_column] or ""
        elif a.text_dir:
            f = os.path.join(a.text_dir, slug(url) + ".txt")
            text = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
        else:
            sys.exit("ERROR: give --text-dir or --text-column (page body text is needed).")
        toks = tokens(text)
        words = int(num(r.get(m["words"]))) if m["words"] and r.get(m["words"]) else len(toks)
        g = gsc.get(nurl(url), [0, 0, 0, 0])
        if a.group_regex:
            mm = re.search(a.group_regex, urlparse(url).path)
            grp = mm.group(1) if mm and mm.groups() else (mm.group(0) if mm else "(other)")
        else:
            segs = [s for s in urlparse(url).path.split("/") if s]
            grp = "/" + "/".join(segs[:a.group_depth]) + "/" if len(segs) > a.group_depth else "/(root)"
        pages.append(dict(url=url, key=nurl(url), group=grp, indexable=(r[m["index"]].strip().lower() == "indexable"),
                          index_status=(r.get(m["index_status"]) or "") if m["index_status"] else "", words=words, toks=toks,
                          labels=set(x.lower() for x in LABEL.findall(text)), clicks_b=g[0], impr_b=g[1], clicks_a=g[2], impr_a=g[3]))
    if not pages:
        sys.exit("ERROR: no indexable-status 200 HTML pages found in the crawl file.")

    groups = defaultdict(list)
    for p in pages:
        groups[p["group"]].append(p)

    for grp, ps in groups.items():
        n = len(ps)
        for p in ps:
            p["sh"] = shingles(p["toks"], a.shingle)
        cnt = defaultdict(int)
        for p in ps:
            for s in p["sh"]:
                cnt[s] += 1
        need = max(3, math.ceil(a.boilerplate_pct * n))
        for p in ps:
            p["core"] = {s for s in p["sh"] if cnt[s] < need} if n >= 3 else set(p["sh"])
            p["boiler_share"] = 1 - (len(p["core"]) / len(p["sh"])) if p["sh"] else 0.0
        # pairwise Jaccard on core shingles
        for p in ps:
            p["nearest"], p["nearest_j"] = None, 0.0
        pairs = {}
        for i, p in enumerate(ps):
            for q in ps[i + 1:]:
                u = len(p["core"] | q["core"])
                j = len(p["core"] & q["core"]) / u if u else 0.0
                pairs[(p["key"], q["key"])] = j
                for x, y in ((p, q), (q, p)):
                    if j > x["nearest_j"] or (j == x["nearest_j"] and x["nearest"] and y["key"] < x["nearest"]["key"]):
                        x["nearest"], x["nearest_j"] = y, j
        # near-duplicate clusters among indexable pages
        parent = {p["key"]: p["key"] for p in ps}
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        by = {p["key"]: p for p in ps}
        for (x, y), j in pairs.items():
            if j >= a.dup_threshold and by[x]["indexable"] and by[y]["indexable"]:
                parent[find(x)] = find(y)
        comp = defaultdict(list)
        for p in ps:
            comp[find(p["key"])].append(p)
        for c in comp.values():
            for p in c:
                p["cluster"] = [q["key"] for q in c]; p["cluster_urls"] = [q["url"] for q in c]
            if len(c) > 1:
                c.sort(key=lambda p: (-p["clicks_a"], -p["impr_a"], -p["words"], p["key"]))
                for p in c:
                    p["survivor"] = c[0]
        # unique share
        for p in ps:
            others_all = set().union(*[q["core"] for q in ps if q is not p]) if n > 1 else set()
            outside = set().union(*[q["core"] for q in ps if q["key"] not in p["cluster"]]) if len(p["cluster"]) < n else set()
            p["uniq_all"] = len(p["core"] - others_all) / len(p["core"]) if p["core"] else 0.0
            p["uniq_out"] = len(p["core"] - outside) / len(p["core"]) if p["core"] else 0.0
        # template slots: labels present on at least half of the group's pages
        lc = defaultdict(int)
        for p in ps:
            for l in p["labels"]:
                lc[l] += 1
        slots = sorted(l for l, c in lc.items() if c >= max(2, math.ceil(0.5 * n)))
        for p in ps:
            p["missing"] = [s.title() for s in slots if s not in p["labels"]]

    res = []
    for p in sorted(pages, key=lambda x: (x["group"], x["key"])):
        trend = (p["impr_a"] - p["impr_b"]) / p["impr_b"] if p["impr_b"] else None
        tr = "n/a" if trend is None else "%+.0f%%" % (trend * 100)
        if not p["indexable"]:
            rec, why = "NO ACTION", "Already non-indexable (%s). Nothing to prune; check the canonical target is the page you want." % (p["index_status"] or "Non-Indexable")
        elif len(p["cluster"]) > 1 and p["survivor"] is not p:
            s = p["survivor"]
            rec = "MERGE"
            why = "Near-duplicate of %s (similarity %.2f). %s keeps the traffic (%.0f clicks vs %.0f). Redirect this page there and move any unique facts across." % (
                urlparse(s["url"]).path, p["nearest_j"], urlparse(s["url"]).path, s["clicks_a"], p["clicks_a"])
            p["merge_into"] = s["url"]
        else:
            thin = p["uniq_out"] < a.keep_unique or p["words"] < a.min_words
            demand = p["impr_a"] >= a.min_impressions
            sv = " It is the survivor of a near-duplicate group with %s." % ", ".join(urlparse(q).path for q in p["cluster_urls"] if q != p["url"]) if len(p["cluster"]) > 1 else ""
            if not thin:
                rec, why = "KEEP", "%d words, %.0f%% unique text outside its own duplicate group, impressions %s.%s" % (p["words"], p["uniq_out"] * 100, tr, sv)
            elif demand:
                rec = "ENRICH"
                miss = ", ".join(p["missing"]) if p["missing"] else "no template fields missing; add original data, examples or a real comparison"
                why = "Thin (%d words, %.0f%% unique) but it still gets %.0f impressions (%s). Missing unique data: %s.%s" % (p["words"], p["uniq_out"] * 100, p["impr_a"], tr, miss, sv)
            else:
                rec = "NOINDEX"
                why = "Thin (%d words, %.0f%% unique) and only %.0f impressions in the latest period (%s). Noindex it, or fold it into a stronger page, until it has unique data.%s" % (
                    p["words"], p["uniq_out"] * 100, p["impr_a"], tr, sv)
        res.append(dict(url=p["url"], group=p["group"], recommendation=rec, words=p["words"], unique_vs_others=round(p["uniq_out"], 4),
                        unique_vs_all=round(p["uniq_all"], 4), nearest=p["nearest"]["url"] if p["nearest"] else None,
                        nearest_similarity=round(p["nearest_j"], 4), impressions_before=p["impr_b"], impressions_after=p["impr_a"],
                        trend=tr, merge_into=p.get("merge_into"), missing=p["missing"], reason=why))

    L = ["# Template page pruning report", "",
         "Method: word %d-grams per page. Shingles that appear on %.0f%% or more of a template's pages are treated as shared boilerplate and ignored. Similarity is Jaccard on the rest. Unique share is the part of a page's own text found on no other page outside its near-duplicate group (%.2f or more similarity counts as a near-duplicate). Recommendations are leads: read each page before you act." % (a.shingle, a.boilerplate_pct * 100, a.dup_threshold), ""]
    for grp in sorted(groups):
        L += ["## Template %s (%d pages)" % (grp, len(groups[grp])), "",
              "| Page | Recommendation | Words | Unique (outside dup group) | Unique vs all | Nearest page | Similarity | Impressions before > after | Trend |",
              "|---|---|---|---|---|---|---|---|---|"]
        for r in [x for x in res if x["group"] == grp]:
            L.append("| %s | %s | %d | %.0f%% | %.0f%% | %s | %.2f | %.0f > %.0f | %s |" % (
                urlparse(r["url"]).path, r["recommendation"], r["words"], r["unique_vs_others"] * 100, r["unique_vs_all"] * 100,
                urlparse(r["nearest"]).path if r["nearest"] else "-", r["nearest_similarity"], r["impressions_before"], r["impressions_after"], r["trend"]))
        L.append("")
        for r in [x for x in res if x["group"] == grp]:
            L.append("- %s: %s. %s" % (urlparse(r["url"]).path, r["recommendation"], r["reason"]))
        L.append("")
    text = "\n".join(L) + "\n"
    print(text)
    if a.out:
        open(a.out, "w").write(text)
    if a.json:
        json.dump(res, open(a.json, "w"), indent=2)


if __name__ == "__main__":
    main()
