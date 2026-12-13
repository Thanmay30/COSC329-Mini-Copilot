# N-gram token prediction

Both families were scored on the same 468,931 kept Python tokens from the 364 held-out files (`skipped_files` = 0). The expected string is that token. The word model sees the previous kept tokens. The letter model sees only the source before the token and spells with `complete_token` (`max_context` = n − 1). Empty strings stay in the denominator. Accuracy and edit distance below are copied from `results/evaluation.csv`.

| family | n | correct | accuracy | mean edit distance | coverage | backoff rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| word | 1 | 37266 | 0.079470 | 4.922065 | 1.000000 | 0.000000 |
| word | 2 | 86726 | 0.184944 | 4.837639 | 1.000000 | 0.153502 |
| word | 3 | 127436 | 0.271759 | 4.749741 | 1.000000 | 0.365977 |
| word | 4 | 135714 | 0.289411 | 4.710714 | 1.000000 | 0.559850 |
| word | 5 | 143398 | 0.305798 | 4.661888 | 1.000000 | 0.723200 |
| word | 6 | 144844 | 0.308881 | 4.685169 | 1.000000 | 0.821112 |
| word | 7 | 145245 | 0.309736 | 4.702502 | 1.000000 | 0.886007 |
| word | 8 | 145630 | 0.310557 | 4.700724 | 1.000000 | 0.913712 |
| word | 9 | 145901 | 0.311135 | 4.696454 | 1.000000 | 0.930794 |
| word | 10 | 146023 | 0.311395 | 4.692678 | 1.000000 | 0.941173 |
| letter | 1 | 0 | 0.000000 | 5.003879 | 0.000000 | 0.000000 |
| letter | 2 | 8876 | 0.018928 | 23.859348 | 0.427304 | 0.000004 |
| letter | 3 | 34419 | 0.073399 | 9.064694 | 0.722799 | 0.019512 |
| letter | 4 | 61662 | 0.131495 | 12.082481 | 0.742557 | 0.048745 |
| letter | 5 | 76913 | 0.164018 | 6.311632 | 0.745238 | 0.102665 |
| letter | 6 | 85477 | 0.182281 | 7.039385 | 0.748893 | 0.184982 |
| letter | 7 | 96702 | 0.206218 | 6.912836 | 0.761752 | 0.255728 |
| letter | 8 | 103051 | 0.219757 | 6.733202 | 0.774093 | 0.322653 |
| letter | 9 | 109786 | 0.234120 | 6.608100 | 0.781895 | 0.390588 |
| letter | 10 | 114354 | 0.243861 | 6.229450 | 0.789528 | 0.445477 |

Every row has `target` = `python-token` and `predictions` = 468931. The latency ranges written here belong to the earlier timing of that run. Later evaluation rewrote `results/evaluation.csv`, and latency changes with the machine. Use the CSV latency column only as a local timing, not as a comparison metric. Accuracy, edit distance, coverage, and backoff in the table above still match the current CSV.

## Why accuracy moves with n

An order-n table can condition on at most n − 1 previous symbols. Prediction uses the longest context that training actually counted. If that history is missing, the model drops symbols from the left until it hits a stored context. The last step is the unigram. `backoff_rate` is the share of positions whose matched order was shorter than `min(n, available context + 1)`. The probability on a hit is the winning count divided by the total count at that context.

Most of the word gain arrives by n = 5. Accuracy goes from 0.079470 at n = 1 to 0.305798 at n = 5 (143,398 correct). From n = 5 to n = 10 it only reaches 0.311395 (146,023 correct), a gain of 2,625 tokens. Over the same stretch the backoff rate goes from 0.723200 to 0.941173. At n = 10, the CSV backoff rate is 0.941173. That rate counts positions whose matched order was shorter than the context the prefix could support. It is not a separate count of histories that were never seen. The guess then comes from a shorter table. The histories that do hit are specific enough to add those 2,625 exact matches, and too rare to bend the curve much further. That is the sparsity: longer rows of Python tokens are usually new, so extra order mostly repeats a shorter model.

The word unigram is `)`, 32,775 of 412,231 training tokens. With no context the model emits that one symbol every time, and it is right on 37,266 test tokens (accuracy 0.079470). Coverage stays 1.000000 at every word n because the unigram is always there.

Mean edit distance is a different ranking. The word minimum is n = 5 at 4.661888. It rises to 4.685169 at n = 6 and finishes at 4.692678 for n = 10. The extra exact matches after n = 5 sit beside misses that are slightly farther from the true token.

## Letter tokens, backoff, and the n = 2 spike

The letter model predicts one character at a time. `complete_token` stops on whitespace or on a Python token boundary. It is not told the true length. The backoff rate and the probability stored for a letter prediction describe the first character only. Later characters can match a different context.

The letter unigram is a space, 732,756 of 2,986,565 training characters. `complete_token` will not start a token with whitespace, so n = 1 writes an empty string at every position: accuracy 0.000000, coverage 0.000000. The mean edit distance 5.003879 is the mean length of the true token, because the distance from an empty guess to that token is its length.

At n = 2 the one-character context is almost always in the table (backoff rate 0.000004). The model leaves the space unigram and starts spelling. Coverage rises to 0.427304, accuracy only to 0.018928, and mean edit distance jumps to 23.859348. A short context is enough to emit a long wrong token, and a long wrong token costs more edit distance than saying nothing. Latency is not used for that comparison, because it changes when evaluation is rerun.

From n = 3 onward token accuracy rises at every step: 0.073399, 0.131495, 0.164018, 0.182281, 0.206218, 0.219757, 0.234120, 0.243861. Coverage rises with it, to 0.789528 at n = 10, so about 21% of n = 10 letter predictions are still empty and still count against accuracy. First-character backoff rises from 0.019512 at n = 3 to 0.445477 at n = 10. Longer character histories are often missing, and the ones that are present keep improving the spelled token. This curve is still climbing at n = 10. It does not show the flat stretch the word model shows after n = 5.

Edit distance does not follow that climb. It is 9.064694 at n = 3, 12.082481 at n = 4, 6.311632 at n = 5, and 6.229450 at n = 10. n = 4 is exact more often than n = 3, and its average miss is farther away.

## Which n wins

Selection is exact token accuracy. Ties would go to the smaller n. There is no tie.

- Best word model: n = 10, accuracy 0.311395, mean edit distance 4.692678. Correct on 146,023 of 468,931 tokens.
- Best letter model: n = 10, accuracy 0.243861, mean edit distance 6.229450. Correct on 114,354 of 468,931 tokens.

Word n = 10 is also ahead of letter n = 10 on edit distance (4.692678 versus 6.229450). The letter model closes some of the accuracy gap as n grows: 0.141780 at n = 5 (0.305798 versus 0.164018) and 0.067534 at n = 10 (0.311395 versus 0.243861).

Word n = 5 and word n = 10 are close on accuracy (0.305798 versus 0.311395). n = 5 has the better mean edit distance (4.661888 versus 4.692678). For the editor, word n = 10 is the model to load. Tab inserts the exact string, and n = 10 adds 2,625 exact tokens over n = 5. n = 5 is the alternative when the size of a miss matters more than that accuracy gap. Letter n = 10 is the letter model to load. Its accuracy is still rising at the top of the range, so a smaller letter n gives up exact tokens rather than sitting on a plateau.

## Week 9 letter numbers are a different target

Week 9 letter word accuracy was whitespace-based and is not comparable. At n = 10 that older table reported accuracy 0.1249 and mean edit distance 8.2078 on 295,493 whitespace-separated words. The character model spelled until whitespace, and punctuation stayed attached to the word. This run spells to a Python token boundary and scores the same 468,931 tokens as the word model. The letter n = 10 figure to cite is 0.243861 accuracy and 6.229450 mean edit distance.

The word tokenizer is unchanged. Rounded to four decimals, every word row matches `results/week9-evaluation.txt`, including word n = 10 accuracy 0.3114 and word n = 5 mean edit distance 4.6619.

Next-character accuracy is only in `results/letter_character_accuracy.csv`, marked `diagnostic`. At n = 10 it is 0.627068 on 3,260,303 characters (0.6271 to four decimals, the Week 9 character figure, same prediction count). A correct next character is not a correct token. Those numbers are not in `evaluation.csv` and they are not on the two figures.
