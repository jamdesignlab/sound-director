# Run the checks locally

Start in the repository root. Python 3.10+ is sufficient for the unit tests and the score recount. Install FFmpeg and ffprobe on PATH for the media tests and the audio replay. No generation, model account or network access is needed for these commands.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B evidence/score.py
python3 -B evidence/replay.py
```

The tests cover install, backup, symlink handling, archive contents, cue validation, dialogue, loops, gain automation, score logic and source integrity. The FFmpeg tests exercise real video and audio exports, frame order in portrait and landscape, metadata and chapter removal, marker escaping and local input restrictions. Without the media tools those tests are marked skipped.

The [score recount](BENCHMARKS.md) starts from observed detections and anonymized counts. The [audio replay](evidence/REPLAY.md) starts from 51 source recordings and verifies the timing editor’s output sample for sample with the archived playback gain. They cover different parts of the experiment.

To redraw the example chart, give the material, take and an unused filename.

```sh
python3 -B evidence/plot.py ceramic 1 ceramic-check.svg
```

## Verify the install archives

```sh
(cd downloads && shasum -a 256 -c SHA256SUMS)
python3 -B package_skill.py output/build
```

The builder refuses to overwrite an existing archive. It checks relative links, filters the skill payload and verifies each archived file against the source. Rebuilding with different compression library versions can change the archive digest. Compare extracted files if necessary.

## Check the finished examples

Open the [film gallery](examples/index.html) in a local checkout. All three clips play the Sound Director mix. Independent blind evaluation requires fresh material and anonymized assignments.

For [note accuracy](evidence/notation/README.md), run `python3 evidence/notation.py`. To enable the optional conversion tests, use Python 3.11 with the [notation dependencies](requirements/README.md).
