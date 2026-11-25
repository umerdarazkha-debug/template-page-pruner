#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
PY="uv run --python 3.12 scripts/prune.py"
F=tests/fixtures
fail=0
python3 tests/build_fixtures.py || exit 1
has() { if grep -qF -- "$3" <<<"$2"; then echo "ok   $1"; else echo "FAIL $1: missing '$3'"; fail=1; fi; }
not() { if grep -qF -- "$3" <<<"$2"; then echo "FAIL $1: should not contain '$3'"; fail=1; else echo "ok   $1"; fi; }

# Hand derivation (see tests/build_fixtures.py): every page has 40 shared boilerplate tokens + unique tokens U.
# Non-boilerplate 5-gram shingles per page = len(U). Gamma and Delta share U (300 tokens); Delta changes
# 3 interior tokens, so 3 x 5 = 15 shingles differ. Intersection 285, union 315, Jaccard = 0.90.
# Unique vs all others = 15/300 = 5%. Survivor = gamma (40 clicks vs 10).
check() {
  out="$1"; tag="$2"
  has $tag-beta   "$out" "| /compare/acme-vs-beta | KEEP | 360 | 100% | 100% | - | 0.00 | 1000 > 1100 | +10% |"
  has $tag-gamma  "$out" "| /compare/acme-vs-gamma | KEEP | 340 | 100% | 5% | /compare/acme-vs-delta | 0.90 | 800 > 900 | +12% |"
  has $tag-delta  "$out" "| /compare/acme-vs-delta | MERGE | 340 | 100% | 5% | /compare/acme-vs-gamma | 0.90 | 500 > 300 | -40% |"
  has $tag-merge  "$out" "Near-duplicate of /compare/acme-vs-gamma (similarity 0.90)"
  has $tag-echo   "$out" "| /compare/acme-vs-echo | ENRICH | 160 |"
  has $tag-miss   "$out" "Missing unique data: Integrations, Security, Support."
  has $tag-fox    "$out" "| /compare/acme-vs-foxtrot | NOINDEX | 100 |"
  has $tag-golf   "$out" "| /compare/acme-vs-golf | NO ACTION |"
  not $tag-no-asset "$out" "logo.png"
  not $tag-no-404 "$out" "old-page"
}
out=$($PY --crawl $F/internal_html.csv --text-dir $F/text --gsc-before $F/gsc-before.csv --gsc-after $F/gsc-after.csv)
check "$out" textdir
# body text from a crawl column gives the same answers
out=$($PY --crawl $F/internal_html.csv --text-column "Body Text" --gsc-before $F/gsc-before.csv --gsc-after $F/gsc-after.csv)
check "$out" column
# compare-style GSC export (two periods in one file) gives the same answers
out=$($PY --crawl $F/internal_html.csv --text-dir $F/text --gsc $F/gsc-compare.csv)
check "$out" compare

# Raising the duplicate threshold above 0.90 must stop the MERGE (negative case)
out=$($PY --crawl $F/internal_html.csv --text-dir $F/text --gsc $F/gsc-compare.csv --dup-threshold 0.95)
not nodup-merge "$out" "| MERGE |"

# missing text input must fail
$PY --crawl $F/internal_html.csv --gsc $F/gsc-compare.csv >/dev/null 2>&1 && { echo "FAIL no-text accepted"; fail=1; } || echo "ok   no-text rejected"

[ $fail -eq 0 ] && echo "ALL PASS" || { echo "FAILED"; exit 1; }
