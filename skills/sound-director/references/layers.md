# Change one part of a recording

Use only audio the user provided or authorized from their library. Save a copy. Keep real silence. Do not fill missing passages, invent notation or turn a new composition into MIDI.

**Have the session?** Use the actual tracks. For new work, generate separately only the parts that must move or mute. Keep music together when its players need to interact. Keep dry speech separate. Save the local project, approved WAV files and private continuation state. Never publish that state.

Run these shell examples from the skill folder with absolute paths to media and outputs in your project. Keep virtual environments outside the skill so updates can back it up. Separation and transcription also require FFmpeg. On Windows use the environment’s `Scripts/python.exe` instead of `bin/python`.

**Have one exact layer and the mix?** Align and subtract it. This often works for removing a known voice-over or replacing an old score. Use same-rate WAV or FLAC. The helper checks the match, estimates a single level and sample offset, and saves the removed sound, residual and evidence in a new folder.

```sh
envdir="$HOME/.cache/sound-director/recover"
python3 -m venv "$envdir"
"$envdir/bin/python" -m pip install numpy scipy soundfile
"$envdir/bin/python" scripts/recover.py mix.wav known.wav recovered
```

Check both files against the mix at the beginning, middle and end. Stop on a weak match. Compression can leave residue. A different take, looping, a gain ride, effects or clock drift can spoil the match. Check the memory estimate for long sessions and use aligned excerpts if necessary.

**Only have the mix?** For estimates of vocals, drums, bass and other, use optional local [Open-Unmix](https://github.com/sigsep/open-unmix-pytorch) with [Rostrum’s ONNX export](https://huggingface.co/rostrumstudios/umxhq/tree/6fbcfeab53e846b0fdbf4ae94ea5217453f785b9). The setup downloads and verifies the model once. The media stays local.

```sh
envdir="$HOME/.cache/sound-director/separate"
python3 -m venv "$envdir"
"$envdir/bin/python" -m pip install -r scripts/separation-requirements.txt
"$envdir/bin/python" scripts/separate.py --setup
"$envdir/bin/python" scripts/separate.py mix.wav parts
```

Listen to the target alone and in context. Check cymbals, breath, bass attacks and the end of each line. Leakage and missing harmonics are common. If a small level change suffices, blend with the original. Identify estimates as such.

**Need a printable score?** Use the [notation guide](notation.md).

**Need only MIDI from an existing performance?** Use a clear pitched part, preferably isolated. [Basic Pitch](https://github.com/spotify/basic-pitch) estimates note events with performed timing. This optional setup uses [uv](https://docs.astral.sh/uv/) and Python 3.11 on Apple silicon. It overrides Basic Pitch 0.4.0’s resampy cap with 0.4.3 so the import works with current setuptools. Keep this environment isolated.

```sh
envdir="$HOME/.cache/sound-director/notes"
uv venv --python 3.11 "$envdir"
uv pip install --python "$envdir/bin/python" -r scripts/transcription-requirements.txt --override scripts/transcription-overrides.txt
"$envdir/bin/python" scripts/transcribe.py performance.wav estimate.mid
```

Use this only for transcription of an authorized recording. Verify against the source. Disclose uncertain onsets, octave errors and any unverified notes. The helper makes no accompaniment. Without local execution, return the available audio and describe any unperformed step.
