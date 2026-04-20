# GitHub Stars Archive

This repository stores a readable archive of your GitHub starred projects.

## What it generates

- `stars/README.md`: a browsing-friendly index of all starred repositories
- `stars/data/stars.json`: structured data for search, scripts, or later analysis

## One-time setup

1. Create a new private repository on GitHub, for example `github-stars-archive`.
2. Push this project into that repository.
3. Create a GitHub Personal Access Token that can read your starred repositories.
4. Add that token to the repository as a secret named `STARS_TOKEN`.

## Local run

```bash
export GITHUB_TOKEN=your_token_here
python3 scripts/export_stars.py
```

## Automated sync

After the repository is on GitHub and `STARS_TOKEN` is configured, the included workflow at `.github/workflows/sync-stars.yml` can:

- run manually
- run every day
- commit updated star data back into the repository

## Notes

- The archive stores metadata only, not full copies of other repositories.
- If you want, this project can be extended later to also snapshot each repo's README.
