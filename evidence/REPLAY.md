# Replay the contact edits

The 51 FLAC files contain the original eight-second, nonmusical Sound takes used for the timing study. They are lossless copies with metadata removed. The source manifest records each file hash, decoded PCM hash, target times, recorded matching gain and expected edited PCM hash.

From the release root, with Python 3 and FFmpeg on the path, run

```sh
python3 evidence/replay.py
```

To place temporary WAVs in a chosen existing directory, add `--scratch DIRECTORY`. Only one take is processed at a time. The temporary files are removed after each take.

The script verifies the FLAC and decoded PCM, imports the shipped contact editor, and places the selected contact at the archived target times. It applies the recorded constant listening gain to the PCM16 edit and compares the resulting PCM hash with the archived matched output. It does not download files or call a model.

The local replay passed all 51 of 51 matched PCM hashes with Python 3.13.3 and FFmpeg 9.0.1. Different numerical libraries or platform math can affect sample rounding. A mismatch is reported as a failure.

This checks the deterministic edit and recorded gain against the archived output. It does not regenerate the Sound takes, rerun the onset detector, independently validate the target annotations, or recompute the three-arm loudness matching. The archived gain is an input to this replay. The result therefore does not by itself establish perceptual quality or a whole-skill advantage.
