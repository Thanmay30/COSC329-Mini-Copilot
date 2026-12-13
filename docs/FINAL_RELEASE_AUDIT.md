# Final release audit

Audit date: 12 Dec 2026.

The finalization pass used the release tree, recounted the dataset, rechecked the 21 result rows, reran the unit suite, queried the live editor API, and exercised the browser editor.

## Verified

- 1,248 Python files, 884 training and 364 testing.
- 412,231 training tokens and 468,931 testing tokens.
- No overlapping projects. The only shared file hash is empty.
- All 21 accuracy values equal `correct / predictions` at six decimals.
- Baseline suite: 70 tests passed.
- Suite after the added regression checks: 78 tests passed.
- Current suite, after the completed-keyword recovery check: 79 tests passed.
- Live models loaded: `word-ngram-n10`, `letter-ngram-n10`, `ast-syntax`.
- Browser checks covered comparison, switching, Tab, Escape, empty suggestions, reset, and rapid switching.

## Remaining student action

Add personal editor observations using the worksheet in `docs/EDITOR_EXPERIENCE.md` and the blank notes in report section 8.

## GitHub layout

The public repository root is the project root. Downloaded sources and trained pickles stay out of Git and are restored or rebuilt with the README commands.
