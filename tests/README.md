# Japanese layout regression gate

Run from any directory before publishing, with the Blue Ocean virtual environment
(Python, Janome, Playwright; installed Microsoft Edge). The script resolves the
project from its own file, tests every HTML file recursively under `public/` at
390, 768, 900, 1024, 1280, 1366, 1440, 1600 and 1920 pixels, then repeats with `word-break: normal` to
simulate a browser without auto-phrase. It fails for horizontal overflow, missing
images, split protected units or dictionary terms, prohibited punctuation,
single-character final lines, missing reviewed editorial breaks or unintended breaks in reviewed paragraphs.
Explicit author-chosen breaks are checked in live layout and cannot follow a comma. External network is blocked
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
public and docs assets before publishing. Human editorial structure is mandatory before publication: group related sentences
in one paragraph; open a new paragraph or deliberately use an inline
`<br class="editorial-break">` at an independent thought, meaningful contrast,
or rhetorical transition. Do not break automatically at every sentence ending,
after a comma, inside quotations/terms, or immediately after a connector.
Use blank Markdown lines for new paragraphs; a source soft newline is not a
hard break. Existing 38 reviewed paragraphs and their 50 breaks are persisted
in editorial_layout.json by exact whitespace-insensitive visible text and
character offset. If editing an existing paragraph, review and update its entry.
For new paragraphs, write explicit meaningful breaks; do not add blanket
punctuation heuristics. Verify the reading experience manually on desktop and
mobile after running both `tests/test_sentence_breaks.py` and the layout audit.
For a non-Edge environment install Playwright Chromium or pass `--browser`
with a compatible Chromium executable. Native and fallback must both pass.
