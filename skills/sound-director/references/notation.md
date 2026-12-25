# Notes you can use

Start with the closest source the user has permission to edit. Prefer their MIDI or uncompressed partwise MusicXML. For a recording, isolate the clearest pitched part first. Preserve the original. Use `--held-note` only for one sustained pitch, never for a phrase.

Return `performance.mid` for playback, `score.musicxml` for editing and `score.pdf` for printing. Listen against the source and open the score. Check octave jumps, repeated attacks, bar lines and drum parts. Say which notes or settings need review. If local execution is unavailable, explain which exports remain to be made.

## Run locally

From the skill folder, install the optional tools once in a new [uv](https://docs.astral.sh/uv/) environment.

```sh
envdir="$HOME/.cache/sound-director/notation"
uv venv --python 3.11 "$envdir"
uv pip install --python "$envdir/bin/python" -r scripts/notation-requirements.txt
"$envdir/bin/python" scripts/notation.py input.mid new-score
```

For a recording, add FFmpeg and the [transcription dependencies](layers.md) in that environment.

```sh
uv pip install --python "$envdir/bin/python" -r scripts/transcription-requirements.txt --override scripts/transcription-overrides.txt
"$envdir/bin/python" scripts/notation.py take.wav new-take
```

Use an unused output folder each time. Pass `--bpm` and `--meter` for known recording settings. Unspecified audio settings use a working grid of 120 quarter notes per minute and 4/4. These are layout defaults. Check `review.json` for assumptions. Change `--grid` from `straight` (sixteenths) to `triplets` or `fine` (thirty-seconds) if the rhythm calls for it.

Supplied MIDI is copied intact, including metadata. The score rounds a separate copy to a beat grid and uses concert pitch. Drum notation marks rhythm only. Split MIDI at meter changes. Pedal, bends, dynamics and key spelling need human review. MusicXML input retains the source notation and gets a playback MIDI interpretation. Treat all audio-derived notes as estimates.
