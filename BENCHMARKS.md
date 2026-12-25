# What does the skill change?

We tested three questions. Can an editor place an existing sound at a known time? Can it recognize the exact layer used in a mix? Does the soundtrack improve when a creator simply asks for sound? Each question needs a different test.

[Listen to four comparisons](examples/index.html) · [Replay the contact edits](evidence/REPLAY.md) · [Recount the scores](evidence/score.py)

## 1. Can you keep the recording and fix its timing?

We took 17 eight-second schedules from the [Greatest Hits](https://andrewowens.com/vis/) test annotations, one per material. We used the busiest eligible schedule for each material. The 122 distinct human-marked contacts appear in three OpenAI Sound takes apiece, giving 366 timing opportunities across 51 recordings.

The generation request and both editors received the **same target times**. Each editor could select a strike within the recording and use it again. Both worked on identical copies of each take. The independent control was a separate editing algorithm written by Codex. Neither editor could request another take. The unedited take received only a gain adjustment for playback.

| At 50 ms | Matched | Extra | Missed | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Unedited Sound | 16 | 212 | 350 | 7.0% | 4.4% | **5.4%** |
| Sound Director edit | 363 | 0 | 3 | 100.0% | 99.2% | **99.6%** |
| Independent edit | 363 | 0 | 3 | 100.0% | 99.2% | **99.6%** |

The [published detector](https://github.com/cdcd09/v2a-onset-audit/tree/0506380d10ac9dc7f9b7c60d0cb1f9d8be058b5b) processes audio without the target list. The scoring step matches detected attacks to targets strictly less than 50 ms away, one to one. Precision is the fraction of detected attacks that match. Recall is the fraction of targets found. F1 is their harmonic mean. The table pools events. The recount independently maximizes the number of matches and recovers the same totals. The largest difference in integrated loudness within a comparison was 0.09 LU.

**What changed with the detector?** At 100 ms and 300 ms the unedited F1 rose to 20.9% and 49.2%. Both edited results stayed at 99.6%. A separate spectral-flux detector with [mir_eval](https://mir-eval.readthedocs.io/stable/api/onset.html) at 50 ms gave **11.4%** unedited, **97.6%** for Sound Director and **100%** for the independent edit.

**What went wrong?** The primary detector missed the same dirt tap at 7.989979 seconds on all three takes. About 10 ms remained before the cut. The second detector found those taps, but it also flagged 17 extra attacks in the skill edits. Fourteen came from one cloth take. Reusing the attack repeated part of the tail. Solo the decay before repeating a contact.

This was a retrospective editing study with supplied marks. The gain over the raw recording measures the value of editing. Independent editing reached the same primary score. [Listen to Ceramic](examples/Ceramic-supplied-timing.mp4) or inspect all [targets and detected times](evidence/timing.json).

## 2. Can the editor recognize the exact layer?

We tested [known-layer recovery](skills/sound-director/scripts/recover.py) with 12 music recordings from four briefs, a shared voice-over and three relative levels. Each mixture was tested twice, supplying either the original backing or the original narration. We repeated the check on lossless PCM and on 128 kbit/s AAC. The tool had to infer the level and start position. Controls supplied an absent voice or a different performance.

| Input | Exact layer accepted | Wrong or absent layer rejected | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| PCM | 72 / 72 | 24 / 24 | 100% | 100% | 100% |
| AAC | 72 / 72 | 24 / 24 | 100% | 100% | 100% |

All accepted matches aligned to the correct sample. With AAC, the median improvement in scale-invariant signal-to-distortion ratio was **24.9 dB** for the backing and **28.3 dB** for speech. This measures fidelity to a known source after adjusting for gain. The same recordings recur in these [192 decisions](evidence/recovery.csv). The test covers stable mixes with one surviving original. Compression, dynamic level changes, live recordings and time stretching may break the match. Estimating stems from only a finished mix is a separate task.

## 3. What if the user gives no timing or creative direction?

> Add sound to this video.

Both sides received identical silent pictures and this same creative request. Both could use OpenAI Sound, request multiple recordings and edit freely. Each film received **three first attempts per side**. No editor received another creative prompt. Random generation seeds were uncontrolled.

Blind GPT-6.3 Astra sessions judged the level-matched pairs. **Taste** asks which recording the listener prefers. **Picture fit** asks which one fits what they see. The unit is a film. Each pair needs a majority of votes. Each film needs two of three pairs. A split, tie or missing decision stays visible. Repeated model votes are correlated and do not represent a group of human listeners.

| Study | Films | Taste, skill / standard | Fit, skill / standard | Undecided |
| --- | ---: | ---: | ---: | --- |
| Early development | 2 | 0 / 2 | 0 / 2 | None |
| First reserve set | 12 | 4 / 8 | 7 / 5 | None |
| Action | 8 | 5 / 3 | 5 / 3 | None |
| Movement | 3 | 1 / 0 | 1 / 0 | One split and one incomplete on each question |
| Cloth | 1 | 0 / 1 | 0 / 1 | None |
| [New candidate](evidence/CANDIDATE.md) | 12 | 3 / 5 | 5 / 5 | Four on taste, two on fit |

The first three studies used three blind passes per pair. Later studies used four passes per question in fresh contexts with all combinations of A/B labels and presentation order. The workflow evolved between studies. Keep the results separate. The listening copies used mono audio, which can hide spatial detail. The downloadable video examples use stereo.

- **Distant lightning.** In the [first pair](examples/Distant-lightning.mp4), three of four taste judgments preferred the sharper standard edit. All four fit judgments favored the more distant thunder with the skill. We selected the storm after scoring because the picture-fit contrast was strongest. Across the three movement films, eight of nine pairs were playable. Both sides of one domino pair failed to download audio. The 32 picture-fit judgments went 20–12 for the skill and taste went 15–17.
- **Cloth.** In the [first pair](examples/Cloth-counterexample.mp4), repeated scratches drew attention. In another, a broad swish covered a knock. Standard Codex won two of three pairs on each question. Five human-labeled contacts were hidden from both editors. Mean event F1 across edits was 57.5% for standard and 38.3% with the skill. Some later visible movements lacked a hit label, so an unmatched attack can have a visual reason.

[Latest 12-film candidate trial](evidence/CANDIDATE.md) · [Six-page research note](evidence/research-note.pdf) · [All pair counts](evidence/listening.csv)

## Check the numbers

```sh
python3 evidence/score.py
python3 evidence/replay.py
```

The first command recounts the stored observations, including separate two-sided sign tests on decisive films. These p-values are descriptive across the different studies. The second runs the shipping contact editor on all 51 sources and verifies the matched waveform hashes. It needs FFmpeg. The [replay notes](evidence/REPLAY.md) explain what it verifies. No human ratings are included.

These local evaluations draw on [OpenAI’s guide to skill evaluation](https://developers.openai.com/blog/eval-skills) and the distinction between timing, content and quality in [FoleyBench](https://arxiv.org/abs/2511.13219). They do not establish a leaderboard ranking or a change in OpenAI Sound’s model weights. [Credits and data sources](examples/CREDITS.md).
