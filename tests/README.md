# Japanese layout regression gate

Run from any directory before publishing, with the Blue Ocean virtual environment
(Python, Janome, Playwright; installed Microsoft Edge). The script resolves the
project from its own file, tests every HTML file recursively under `public/` at
390, 768, 900, 1024, 1280, 1366, 1440, 1600 and 1920 pixels, then repeats with `word-break: normal` to
simulate a browser without auto-phrase. It fails for horizontal overflow, missing
images, split protected units or dictionary terms, prohibited punctuation,
single-character final lines, missing explicit Japanese sentence-end line breaks,
or missing regressions. Sentence ends outside quotation marks/parentheses must
start the next sentence on a new row; sentences remain responsive within a row. External network is blocked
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
public and docs assets before publishing. Preserve sentence-end line breaks in prose: one sentence starts a new line.
Never insert an explicit line break after a Japanese comma (、).
An independent transition (e.g. however, therefore) begins a new line as a
new sentence, but do not break after a comma or split a conjunction in the
middle of the same sentence.
Within a sentence use natural wrapping; do not force arbitrary character-width
breaks. Run `tests/test_sentence_breaks.py` to check the shared formatter.
For a non-Edge environment install Playwright Chromium or pass `--browser`
with a compatible Chromium executable. Native and fallback must both pass.
