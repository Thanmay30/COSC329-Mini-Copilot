# Recording checklist

Video: 2 December 2026, 2:00 PM.
Target length: 4 minutes 45 seconds. The script stops at 4:45. The outline block ends at 4:50.
Speaker: Thanmay Gopal.
Deck: open `presentation/index.html` locally. No account and no CDN.
Demo keys: `DEMO_PLAN.md`. Spoken lines: `SCRIPT.md`.

## Before you press record

- [ ] Slide 1 is full screen and the name **Thanmay Gopal** is readable. Do not crop the footer. The name is also in the footer of every slide.
- [ ] Browser zoom is large enough that the blank table on slide 9 can be read on a phone-sized playback window.
- [ ] Notifications are off. No other coursework is visible.
- [ ] You already chose the live demo or a backup. Do not decide that during the take.
- [ ] If the editor starts, you loaded models from `models/manifest.json` and you did not train on camera.
- [ ] You will not name a best model. Slide 9 says "not selected" on purpose.

## While you record

- [ ] **Name visible.** Start on slide 1 and say "I'm Thanmay Gopal" before you leave it. Come back to slide 13, which shows the name again, before you stop.
- [ ] **Purpose and steps.** Slides 2 through 8: input, output, dataset, letter, word, AST, and the two metrics.
- [ ] **One working feature.** Prefer one live editor prediction: a prefix you typed, and the suggestion the server returned. Tab or Escape must match what the panel shows.
- [ ] If the editor is down, the working feature is the test commands in Backup C of `DEMO_PLAN.md`. Read the output. Do not replay an old claim that they passed.
- [ ] **Clear input and output.** Say "this is the input" while pointing at the prefix, and "this is the output" while pointing at the ghost text or at the empty insert.
- [ ] **Honest limitation, said in a full sentence.** Use one of these, whichever matches the take:
  - "The model does not predict indentation or comments."
  - "The AST model is not running. I will not invent a syntax prediction."
  - "The comparable scores are still blank. I am not naming a best model."
  - "Only one model loaded. I am not comparing two models in this take."
- [ ] The Week 9 numbers you may say are preliminary: word token accuracy at n=10 was 0.3114, word mean edit distance at n=5 was 4.6619, and letter character accuracy at n=10 was 0.6271. Say that 0.6271 is character accuracy and must not be compared with the word-token accuracy.
- [ ] Do not read the old letter "word accuracy" column. Do not draw a chart by hand. If the PNG did not load, the dashed box stays empty.

## After you stop

- [ ] Watch the take once. Check that the name is on screen at the start, that one feature actually did something, and that you admitted one limit.
- [ ] **Public link.** Upload the video and submit a link that opens without your laptop. A file that only exists on this machine does not meet that line. Use the submission place the course names.
- [ ] Presentation time is 2 December 2026 at 2:00 PM.
- [ ] **Final deadline: 13 December 2026, 11:59 PM.** That deadline is the code and the written report, not this video.
- [ ] Before the report is turned in, replace the blank cells from `results/evaluation.csv` and `results/ast_evaluation.csv` only. Until those files exist, leave "pending comparable rerun" in place.
