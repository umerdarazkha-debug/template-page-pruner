---
name: template-page-pruner
description: Decide what to do with templated pages (programmatic, comparison, location, "X vs Y" pages). Reads a Screaming Frog Internal HTML export, the page body text, and a Search Console page export for two periods. Per page it measures unique text against the other pages in the same template (shingles and Jaccard, with shared template boilerplate ignored), word count, indexability and impressions trend, then recommends KEEP, ENRICH (names the missing unique data), MERGE (names the page to merge into) or NOINDEX, each with reasons. Use when the user says "which template pages should I noindex", "thin programmatic pages", "near-duplicate comparison pages", "prune my location pages", "scaled content cleanup".
---

# Template page pruner

## Steps

1. Get three inputs:
   - Screaming Frog `Internal > HTML` export (CSV). Needs `Address` and `Indexability`. Uses `Indexability Status`, `Word Count`, `Status Code`, `Content Type` when present.
   - Body text per page. Either a folder of text files named like the URL (host and path with symbols turned into underscores, `.txt`), or a text column in the crawl CSV (set up in Screaming Frog under Configuration > Custom > Extraction, then pass `--text-column "<column name>"`). See `references/inputs.md`.
   - Search Console page data for two periods: `--gsc-before before.csv --gsc-after after.csv` (columns Page, Clicks, Impressions), or one compare-style export with headers like "Last 3 months Clicks" and "Previous 3 months Clicks".
2. Pick the template. The default groups pages by first URL folder (`/compare/`, `/locations/`). Use `--group-depth 2` or `--group-regex "^/(\w+)/"` for others. Run one template at a time if folders mix templates.
3. Run from the skill folder:

```bash
uv run --python 3.12 scripts/prune.py --crawl internal_html.csv --text-dir text/ \
  --gsc-before before.csv --gsc-after after.csv --out prune-report.md --json prune.json
```

4. Read each page flagged ENRICH, MERGE or NOINDEX before you act. Open the page. Say what you saw.
5. For ENRICH, turn the "missing unique data" list into a concrete brief per page (what data to add, where to source it). Do not invent data. Use real figures the user owns or can cite.
6. For MERGE, tell the user to 301 the page into the named survivor and move any facts that exist only on the old page. For NOINDEX, remind them noindex only works if the page is crawlable, and that a sitemap entry should go too.

## Rules (in order)

1. Not indexable already: NO ACTION.
2. Near-duplicate (similarity 0.60 or more with another indexable page): one survivor per group, chosen by latest clicks, then impressions, then words, then URL. The rest are MERGE into the survivor.
3. Otherwise thin means under 300 words or under 50% unique text (measured outside its own duplicate group). Not thin: KEEP.
4. Thin with 100 or more impressions in the latest period: ENRICH. The missing data is the template fields (labels such as "Pricing:" or "Integrations:") found on at least half the template's pages and absent here.
5. Thin with fewer than 100 impressions: NOINDEX.

Thresholds are flags (`--dup-threshold`, `--min-words`, `--keep-unique`, `--min-impressions`, `--boilerplate-pct`, `--shingle`). They are judgement calls, not Google rules. Google does not publish a duplicate-content percentage.

## Limits

- Shingle overlap sees copied wording, not meaning. Two pages can say the same thing in different words.
- Boilerplate removal needs 3 or more pages in the template.
- Impressions in the after period may be affected by Search Console logging errors. Check https://support.google.com/webmasters/answer/6211453 for the dates.
- Screaming Frog column names other than the ones listed above are matched by common spelling. Check `references/inputs.md`.
