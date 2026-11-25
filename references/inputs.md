# Input notes (looked up 2026-11-26)

## Screaming Frog
Source: https://www.screamingfrog.co.uk/seo-spider/user-guide/tabs/ (the page blocked automated fetches; field meanings confirmed from search excerpts of the Screaming Frog guides).
- `Address`: the URL.
- `Indexability`: Indexable or Non-Indexable. `Indexability Status` gives the reason (for example Canonicalised).
- `Word Count`: words inside the body, excluding markup. By default nav and footer are excluded (Config > Content > Area).
- `Closest Similarity Match` and `No. Near Duplicates` exist in Screaming Frog's own duplicate analysis (default threshold 90%). This skill does not need them. It computes its own similarity so boilerplate can be removed first.
- UNVERIFIED: exact header spellings for `Status Code`, `Content Type` and custom extraction columns (for example "Extractor 1 1"). The loader matches `status code`, `status`, `content type`, case-insensitive. For body text, pass the exact column name with `--text-column`.

## Search Console
Source: https://support.google.com/webmasters/answer/12919797 . Exports hold up to 1,000 rows. Exact CSV header spellings are not published (UNVERIFIED). The loader accepts `Page`, `Pages`, `Top pages`, `URL`, `Landing page` with `Clicks` and `Impressions`. For a compare export it reads headers ending in "Clicks" or "Impressions" and treats the first period as the latest.
URLs are matched on host (without www) and path, ignoring scheme, query and trailing slash.
