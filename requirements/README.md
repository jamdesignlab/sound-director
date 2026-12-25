# Optional local dependencies

The installer and package builder use the Python standard library. The timeline and frame-review tools use FFmpeg and ffprobe on your PATH. A fresh skill installation does not install Python packages.

These snapshots pin the Python packages reviewed on **Apple silicon macOS**. They are separate environments. Install only the one you need, with [uv](https://docs.astral.sh/uv/) and the indicated Python version.

| Snapshot | Python | Use |
| --- | --- | --- |
| [Audio](macos-arm64/audio-py313.txt) | 3.13 | Known-layer recovery and attack checks |
| [Separation](macos-arm64/separation-py313.txt) | 3.13 | Estimate sources locally with Open-Unmix |
| [Notation](macos-arm64/notation-py311.txt) | 3.11 | MIDI, MusicXML and printable PDF. Combine with transcription for audio input. |
| [Transcription](macos-arm64/transcription-py311.txt) | 3.11 | Existing performances with Basic Pitch and ONNX |

For example, from the repository root, set up the audio environment and inspect the available options.

```sh
envdir="$HOME/.cache/sound-director/audio"
uv venv --python 3.13 "$envdir"
uv pip install --python "$envdir/bin/python" --no-deps --require-hashes -r requirements/macos-arm64/audio-py313.txt
"$envdir/bin/python" skills/sound-director/scripts/recover.py --help
```

For a different snapshot, change the folder name, Python version and requirements path together. The snapshots include transitive runtime dependencies, so `--no-deps` keeps the installer within the reviewed list. Hash checking verifies the downloaded packages. Isolated builds of source packages may need separate build tools.

The transcription snapshot overrides [Basic Pitch 0.4.0’s resampy cap](https://github.com/spotify/basic-pitch/blob/main/pyproject.toml) to use 0.4.3. The earlier release imports `pkg_resources`, which is absent in current setuptools. A dependency consistency checker may flag that explicit override. We checked the ONNX model load and a silent input with all 48 pinned packages installed. That check does not establish pitch accuracy.

See the [notation guide](../skills/sound-director/references/notation.md) or the [layer guide](../skills/sound-director/references/layers.md) for setup from the skill alone. Model files are separate. Other systems need their own dependency resolution and review.
