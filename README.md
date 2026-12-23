# template-page-pruner

Programmatic, comparison and location pages pile up. Some earn traffic. Many repeat each other. This skill sorts them into KEEP, ENRICH, MERGE and NOINDEX with the numbers behind each call.

## Install

```bash
git clone https://github.com/umerdarazkha-debug/template-page-pruner ~/.claude/skills/template-page-pruner
```

Copy to `~/.claude/skills/template-page-pruner/`. Needs `uv`. Standard library only.

## Use

Ask Claude: "Which of my /compare/ pages should I keep?" and give it the Screaming Frog export, body text and Search Console data. See `SKILL.md`.

## Test

`bash tests/run.sh`. Six synthetic pages: a rich page, a near-duplicate pair (similarity 0.90, 5% unique against all others), a thin page with growing demand, a thin page with none, and a page that is already non-indexable. Runs with text from a folder, from a CSV column, and with a compare-style Search Console export. Offline.

## Limits

Measures wording overlap, not meaning. Thresholds are judgement calls.

## Who made this

Built by [Umer Daraz Khan](https://umerdarazkha-debug.github.io/), an SEO and AI search consultant. If you'd like me to check how ChatGPT, Gemini, Perplexity and Google AI Overviews describe your business, see the [AI Search Visibility Audit](https://umerdarazkha-debug.github.io/#audit).

## License

MIT
