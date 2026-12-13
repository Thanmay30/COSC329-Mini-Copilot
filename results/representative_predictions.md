# Representative predictions

These records are examples, not a replacement for the full-test metrics.

## Live editor prefixes

The following values were returned by the trained models on 12 Dec 2026. They have no held-out label.

| Prefix | Word n=10 | Letter n=10 | AST |
| --- | --- | --- | --- |
| empty buffer | `)` | empty | `import` |
| `for item in ` | `value` | `values` | `result` |
| `if x ==` | `0`, backoff order 3 | empty | `"__main__"` |
| `def add(` | `)` | `)` | `)` |
| `def ` | `main` | `test_script` | `main` |
| `for item in ra` | full token `value`, insert text empty | full token `values`, insert text empty | full token `result`, insert text empty |

## Held-out sample

`results/phase3_sample.jsonl` stores 11,897 systematic held-out positions, taking token indices divisible by 40 in each test file. Each row includes the file, token index, expected token, word prediction, letter prediction, AST prediction, correctness, and edit distance.

An independent recomputation on 12 Dec 2026 found no mismatch between the stored correctness flags or edit distances and a fresh calculation from the stored strings.

On that sample:

- Word exact-match rate: 0.286543
- Letter exact-match rate: 0.233000
- AST exact-match rate: 0.204505
- AST parsed or recovered positions: 4,393, exact-match rate 0.240155
- AST unparsed positions: 7,504, exact-match rate 0.183635

These AST sample values were recomputed after completed keywords were kept during recovery. Word and letter sample values are unchanged.

Sample rates are lower than the full-test rates for the selected models and should not be quoted as the primary results.

## AST examples

`results/ast_examples.md` shows real test cursors, including a correct function-body prediction, a correct call closer, an incorrect attribute prediction, an unparsed import prefix, and a wrong module-level prediction.
