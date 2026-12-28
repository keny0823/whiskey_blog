# Japanese layout regression gate

Run from any directory before publishing, with the Blue Ocean virtual environment
(Python, Janome, Playwright; installed Microsoft Edge). The script resolves the
project from its own file, tests every HTML file recursively under `public/` at
390, 768, 1024, 1280 and 1440 pixels, then repeats with `word-break: normal` to
simulate a browser without auto-phrase. It fails for horizontal overflow, missing
images, split protected units or dictionary terms, prohibited punctuation,
single-character final lines, or missing regressions. External network is blocked
in the browser so test results do not depend on advertising/CDN responses.

```powershell
& '..\.venv\Scripts\python.exe' 'tests\wrap_audit.py'
```

The command above assumes the current directory is the repository root.
For a report add `--report path/to/report.json`. To require a new phrase to
appear and never split, add `--term '銘柄名'` (repeat as needed). Add brand names
and meaningful compound terms to `whiskey_layout.py::_JP_TERMS`, which this
audit imports automatically. Generate new pages through `frame()` or
`standalone()` once, check that the source text is preserved, and sync generated
public and docs assets before publishing. Do not hard-wrap normal prose.
For a non-Edge environment install Playwright Chromium or pass `--browser`
with a compatible Chromium executable. Native and fallback must both pass.
