# Thousand Sons Top Lists

Static report generated from Listhammer's recent Thousand Sons results.

- `index.html` is the published report.
- `build_report.py` refreshes the page from Listhammer's public endpoints.

## Links

- GitHub Pages: https://kaashif.github.io/tsons-listhammer-report/
- Repository: https://github.com/kaashif/tsons-listhammer-report

## Refresh The Report

Prerequisites:

- Python 3. No third-party packages are required.
- Network access to `listhammer.info`.

Run:

```sh
python3 build_report.py
```

Or:

```sh
make refresh
```

This fetches the current Thousand Sons results from Listhammer, expands the top lists, rewrites `index.html`, and keeps the report self-contained.

## Publish Updates

After refreshing:

```sh
git status
git add index.html
git commit -m "Refresh Thousand Sons report"
git push
```

GitHub Pages serves the root of the `main` branch, so pushed changes to `index.html` will publish automatically.

