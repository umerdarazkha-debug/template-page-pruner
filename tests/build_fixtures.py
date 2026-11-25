#!/usr/bin/env python3
"""Six templated pages. Boilerplate B = 40 tokens on every page. Unique text U per page.
Non-boilerplate shingles per page = len(U) (see run.sh for the hand derivation)."""
import csv, os, re
from urllib.parse import urlparse
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
os.makedirs(os.path.join(F, "text"), exist_ok=True)
B = " ".join("shared%d" % i for i in range(40))
def slug(u):
    p = urlparse(u); return re.sub(r"[^A-Za-z0-9.]+", "_", (p.netloc + p.path).strip("/"))
def unique(tag, n, slots):
    """n unique tokens. A slot label starts at each listed position."""
    toks = ["%sw%d" % (tag, i) for i in range(n)]
    for pos, label in slots:
        toks[pos] = label + ":"
    return toks
SLOTS4 = [(0, "Pricing"), (75, "Integrations"), (150, "Support"), (225, "Security")]
U1 = unique("one", 320, SLOTS4)
U2 = unique("two", 300, SLOTS4)
U3 = list(U2)
for pos in (20, 100, 260):          # three interior replacements -> 15 changed shingles
    U3[pos] = "three%d" % pos
U4 = unique("four", 120, [(0, "Pricing")])
U5 = unique("five", 60, [])
U6 = unique("six", 300, [])
base = "https://example.com/compare/"
P = [("acme-vs-beta", U1, 1000, 40, 1100, 60, "Indexable", ""),
     ("acme-vs-gamma", U2, 800, 30, 900, 40, "Indexable", ""),
     ("acme-vs-delta", U3, 500, 12, 300, 10, "Indexable", ""),
     ("acme-vs-echo", U4, 400, 8, 600, 15, "Indexable", ""),
     ("acme-vs-foxtrot", U5, 30, 0, 12, 0, "Indexable", ""),
     ("acme-vs-golf", U6, 90, 1, 80, 1, "Non-Indexable", "Canonicalised")]
texts = {}
with open(os.path.join(F, "internal_html.csv"), "w", newline="") as f, open(os.path.join(F, "gsc-before.csv"), "w", newline="") as gb, \
     open(os.path.join(F, "gsc-after.csv"), "w", newline="") as ga, open(os.path.join(F, "gsc-compare.csv"), "w", newline="") as gc:
    w = csv.writer(f); w.writerow(["Address", "Content Type", "Status Code", "Indexability", "Indexability Status", "Word Count", "Body Text"])
    wb = csv.writer(gb); wb.writerow(["Page", "Clicks", "Impressions"])
    wa = csv.writer(ga); wa.writerow(["Page", "Clicks", "Impressions"])
    wc = csv.writer(gc); wc.writerow(["Top pages", "Last 3 months Clicks", "Previous 3 months Clicks", "Last 3 months Impressions", "Previous 3 months Impressions"])
    for name, U, ib, cb, ia, ca, idx, st in P:
        url = base + name
        text = B + " " + " ".join(U)
        open(os.path.join(F, "text", slug(url) + ".txt"), "w").write(text)
        w.writerow([url, "text/html; charset=utf-8", 200, idx, st, 40 + len(U), text])
        wb.writerow([url + "/", cb, ib]); wa.writerow([url, ca, ia])
        wc.writerow([url, ca, cb, ia, ib])
    w.writerow(["https://example.com/logo.png", "image/png", 200, "Indexable", "", 0, ""])
    w.writerow(["https://example.com/compare/old-page", "text/html", 404, "Non-Indexable", "Client Error", 0, ""])
