# Editor demonstration plan

Use this from 2:30 to 4:20 in the video. The spoken lines are in `SCRIPT.md`. This file is the keystrokes and the backups.

A live session was recorded on 1 December 2026 in `docs/EDITOR_EXPERIENCE.md`. Say the tokens you see on screen. The checks below are what the server returned that day, so a dry run can confirm they still match. Do not type a ghost suggestion by hand.

## Before you record

From the project root:

```bash
cd /Users/thanmaygopal/Documents/a1-329/COSC329-Mini-Copilot
.venv/bin/python editor/server.py
```

Open the local URL printed in the terminal. If the process prints nothing, read `docs/handoff-agent3.md` and use the command written there. Do not guess a port and then narrate the connection error as a model result.

The server should load `models/manifest.json`. It should not train on startup. If `editor/server.py` is missing, use Backup C before you press record.

Dry-run the keys once. Pick the backup then, not during the take.

## What to point at

| On screen | Point at | Say |
| --- | --- | --- |
| Editor surface | The prefix you just typed | "This is the input." |
| Ghost text | The grey suggestion after the cursor | "This is the output: one next token." Read the characters you see. |
| Side panel | Model id | The id that is printed. |
| Side panel | Probability | "This is a count over the counts at the matched context. It is not a calibrated confidence." |
| Side panel | Backoff | "Backoff is on" only if the flag says so. Otherwise say it used the long context. |
| Side panel | Syntax flag | Only if an AST row is visible. "The flag measures the guess. It does not swap the token." |
| Comparison strip | One row per loaded model | Read each token from the row. Skip any row that is an error. |
| Insert behaviour | The caret after Tab, or the unchanged line | "Tab inserted it" or "I did not insert it, because it did not continue what I typed." |

If a label is missing, say the label is missing. Do not describe the panel the architecture doc hoped for.

## Exact sequence

The clock times are cues. Typing may run long. If you reach 4:05, stop after the panel and return to slide 12.

### 2:30 — open the editor

1. Leave slide 11.
2. Focus the editor page. Click the editing area once so the caret is in the page, not in the browser chrome.

Spoken: "I'm leaving the slides and opening the local editor. It should load saved models. It does not train, and it does not call a language model."

### 2:40 — first prefix

Use the Reset control if the buffer is not empty. Then type exactly:

```text
for item in 
```

Include the trailing space. Wait one second.

Checked on the restarted editor: word `value`, letter `values`, AST `result`. If the screen differs, read the screen.

Point at the prefix, then at the ghost text.

Spoken: "This is the input: the prefix on screen. The ghost text is the output, one next token."

### 3:05 — accept or refuse

Look at the suggestion, not at this document.

- If ghost text is visible and the panel's insert text is non-empty and continues the characters already typed: press Tab once. Point at the inserted characters.
- If the insert text is empty, the panel shows a full token that does not continue the prefix, or there is no ghost text: do not press Tab. Point at the full token in the panel. Press Escape once if any ghost text is still showing.

Spoken: "Tab inserts that text only when it continues the characters I already typed. If it does not, I leave it in the panel and I do not insert it."

### 3:25 — side panel

Point, in order, at the model id, the probability, and the backoff flag. Use the sentences in the table above. If latency is shown, you may say the number on screen. Do not compare it with a number you remember.

### 3:40 — second model

1. Click the model picker.
2. If only one model is listed, go to Backup B now.
3. If two or more are listed, choose a different one from the word or letter family first. Leave AST for the next step.
4. Wait one second.
5. Point at the comparison strip. Read the tokens that are printed.

Spoken: "Same prefix. I am reading the other model's row. I am not filling in a token from memory."

### 4:00 — a miss, then incomplete code

The AST model is loaded. After the three-model comparison, you can also show the miss below. Do not say the AST model is absent.

1. Press Command-A, then Delete.
2. Type `if x ==` with no space after `==`. Wait one second.
3. Checked response: word ghost text `0`, with backoff on. Letter ghost text empty.
4. Say that the letter model produced no token, and that `0` is a weak guess.
5. If time remains before 4:15, clear the buffer and type `def add(`.
6. Checked response: both models suggest `)`. That is the incomplete-code case. Do not call it an AST result.

Spoken: "This prefix is incomplete. Both models are still n-grams. The AST model is not running, so there is no syntax flag."

### 4:20 — leave the editor

Switch back to slide 12 and start the limitations section.

## Backup A — the AST model fails

Use this if the AST file is missing, the picker has no AST model, the AST row is an error, or the AST request does not return.

- Do not type `if ready`.
- Stay on the n-gram model that already produced a suggestion.
- Say: "The AST model is not running. I will not invent a syntax prediction. The working feature is the n-gram suggestion on screen."
- On the results slide, leave the AST cells as pending. Do not fill them.

## Backup B — the second model fails

Use this if the picker lists only one model, or the second request errors.

- Do not switch to a name that is not in the manifest.
- Say: "Only one model loaded. I am not comparing two models in this take."
- Keep the one working suggestion on screen long enough to point at the input and the output.
- Skip the comparison strip.

If that one model is an n-gram, you may still type `if ready` and say: "This prefix does not parse. This model is only using tokens, not a recovered AST." Do not call that an AST result.

## Backup C — the editor does not start

Use this if `editor/server.py` is missing, the page does not load, or every model request fails.

- Do not draw ghost text.
- Return to slide 11 and leave the typed prefix visible as the input you would have used.
- Say: "The editor is not running, so there is no live output. The prefix I would have typed is for item in, with a trailing space."
- Then show one working feature in a terminal, from the project root:

```bash
.venv/bin/python tests/test_ngrams.py
.venv/bin/python tests/test_shared.py
```

Read the pass or fail line the terminal prints. The 1 December audit saw 6 passed in `tests/test_ngrams.py` and 12 passed in `tests/test_shared.py`. If today's run differs, read today's line. Say that these tests check the n-grams, edit distance, and suggestion helpers, and that they are not the editor.

Then go to slide 9. The n-gram rows are filled. Leave the AST row pending.
