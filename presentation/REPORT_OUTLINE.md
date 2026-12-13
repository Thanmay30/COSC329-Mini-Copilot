# Final report outline

Use this structure for the December 13 report. The result tables and code are already in the repository; write the methods in your own words and add your own editor observations. Do not describe the developer's scripted checks as a user study.

## 1. Purpose and steps

Explain the goal: predict the next Python token from a prefix using letter n-grams, word n-grams, and an AST-feature model, then compare the results in a local editor. List the actual workflow: collect and pin sources, split by repository, train, evaluate, interpret, and try the editor.

## 2. Dataset and preprocessing

Use `data/sources.md` and `data/processed/split-info.txt`. The corpus has ten public Python repositories. The recorded split is 884/364 files, or 70.83/29.17 percent by file count. It is repository-disjoint. The recorded kept-token counts are 412,231 train and 468,931 test. Rich is 52.6 percent of test tokens, so disclose the token imbalance. Describe the tokenizer exclusions: encoding marker, comments, newlines, indentation, dedent, and end marker.

## 3. Models and unseen contexts

- Letter n-grams: use up to n−1 preceding characters, back off to shorter seen contexts, and spell one token to a boundary or the fixed 80-character limit.
- Word n-grams: use up to n−1 preceding kept tokens and back off to the longest seen history.
- AST model: standard-library `ast`, last 60 lines, recovered syntax slot plus keyword, bracket, dot, and previous-token features; fallback still predicts when recovery fails.

Call the method backoff. Do not call it add-k or a discounted smoother. Explain the limits of the recovery heuristic and that the editor's lexical check does not prove grammatical validity.

## 4. Evaluation design and metrics

The target is the next kept lexical Python token at each held-out token boundary. All 21 configurations use the same target positions. The model sees only the prefix before the target. Accuracy = exact matches / all predictions. Mean edit distance = mean Levenshtein distance, including zero for exact matches and the expected-token length for an empty prediction. Coverage = nonempty predictions / all predictions. Explain that next-character accuracy and partial-token editor behavior are separate measurements.

## 5. Results and interpretation

Report all 21 rows from `results/evaluation.csv` and `results/ast_evaluation.csv`; include accuracy, mean edit distance, coverage, backoff, and sample count. The strongest exact-match result is word n=10; the lowest mean edit distance is word n=5. Word n=10 backs off on 94.1173% of targets under the CSV's available-context definition. Clarify that a separate phase-3 matched-order histogram uses a different definition and is not the CSV rate. The AST CSV records the full-test unparsed count and rate. State that n was not selected on a validation set.

The phase-3 AST recovery sample is systematic (every 40th token index per file), not random. Its 7,517/11,897 unparsed count (63.2%) is a sample statistic; the separately rerun full count is 304,370/468,931 (64.9072%). Keep their denominators and evidence labels distinct.

## 6. Editor experience — complete this yourself

Compare word n=10 and letter n=10 on the same short function or loop. Record one helpful suggestion, one miss or empty suggestion, whether Tab acceptance felt clear, and which model felt more useful and why. Keep observations separate from the numeric benchmark.

| Prefix you typed | Model | Output shown | Helpful, unhelpful, or absent? | Why? |
|---|---|---|---|---|
|  |  |  |  |  |
|  |  |  |  |  |

The developer-observed cases in `docs/EDITOR_EXPERIENCE.md` are examples for rehearsal, not personal experience to copy as your own.

## 7. Limitations and future work

Discuss the held-out token imbalance, limited project diversity, repeated/overlong character completions, poor low-order letter results, frequent short-context fallback at high word orders, parser recovery limits, lack of indentation/comment prediction, and lack of a separate validation set. Potential improvements include a balanced repository/token study, better recovery or an error-tolerant parser, alternatives to greedy character spelling, and a separate validation set.

## 8. Sources and development assistance

Cite the ten repositories and licenses from `data/sources.md`. Update `docs/AI_ASSISTANCE.md` to describe the actual tools and work used in the final branch. Keep the report honest about what was directed, generated, tested, and personally observed.
