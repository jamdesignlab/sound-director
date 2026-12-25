# How accurate are the notes?

We checked two different things. Could a tool hear the right note in a recording? Could it preserve notes already present in a MIDI file?

## One real instrument, one sustained note

We used 72 recordings from the [University of Iowa Musical Instrument Samples](https://theremin.music.uiowa.edu/MIS.html). The [flute](https://theremin.music.uiowa.edu/MIS-Pitches-2012/MISFlute2012.html), [cello](https://theremin.music.uiowa.edu/MIS-Pitches-2012/MISCello2012.html) and [violin](https://theremin.music.uiowa.edu/MIS-Pitches-2012/MISViolin2012.html) each supplied 12 development recordings and 12 new test recordings.

[Basic Pitch](https://github.com/spotify/basic-pitch) often split vibrato into several notes. For a recording already known to contain a single sustained note, Sound Director can use [YIN](https://librosa.org/doc/latest/generated/librosa.yin.html) to estimate one stable pitch over the audible frames. That extra knowledge matters. Leave the option off for melodies and chords.

| Set and method | Matched | Extra | Missed | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development · default | 27 | 69 | 9 | 28.1% | 75.0% | 40.9% |
| Development · held note | 33 | 3 | 3 | 91.7% | 91.7% | 91.7% |
| Fresh files · default | 24 | 63 | 12 | 27.6% | 66.7% | 39.0% |
| **Fresh files · held note** | **30** | **4** | **6** | **88.2%** | **83.3%** | **85.7%** |

The creator's filename gives one reference MIDI pitch per recording. We allowed one exact semitone match per file. Every additional attack counts as an extra, even on the correct pitch. A wrong note is both an extra and a miss. Precision measures how many reported notes matched. Recall measures how many expected notes were found. F1 is their harmonic mean, pooled across files.

**Where it failed.** On the fresh files the held-note option matched 10 of 12 labels for each instrument. Two flute and two cello guesses were one semitone high. It declined two violin samples. Labels describe the intended pitch. We did not independently tune or time the recorded notes.

**Selection.** We kept the source-page order for vibrato flute and bowed strings marked `ff`. We chose 12 equally spaced indices including the endpoints per instrument, rounding to nearest. After the development pass we removed those files and applied the same selection to the remainder. The 72 file digests are distinct. The test uses the same source collection, with overlapping registers. It measures isolated pitch and fragmentation. It cannot establish full-song accuracy, onset timing, or any improvement in the generative model.

[Development records](development.json) · [Fresh records](holdout.json) · [Scorer](../notation.py)

## MIDI to editable sheet music

Four existing local multitrack arrangements contained 2,700 MIDI note starts. We excluded 1,027 channel-10 percussion attacks from the pitch test. The original MIDI copies matched byte for byte. In a separate check, an XML reader counted chords, skipped tie continuations and followed voice backups. It paired each pitched attack once with the same sounding MIDI pitch within one eighth of a quarter note, half the default sixteenth-note grid.

| Arrangement | Reference attacks | Matched | Extra | Missed |
| --- | ---: | ---: | ---: | ---: |
| 1 | 380 | 380 | 0 | 0 |
| 2 | 191 | 191 | 0 | 0 |
| 3 | 856 | 856 | 0 | 0 |
| 4 | 246 | 246 | 0 | 0 |

These are development checks on private arrangements. They test the exported score's pitch and note starts, excluding note lengths, expressive detail, spelling, percussion, engraving quality and playback fidelity. The arrangements stay private.

## Reproduce the checks

Run from the repository root. Recounting saved observations uses standard Python. The other commands use the [optional notation environment](../../skills/sound-director/references/notation.md). Replaying the Iowa check also needs transcription dependencies, FFmpeg and the linked AIFF files saved by their original filenames in one directory. The script verifies SHA-256 before inference.

```sh
python3 evidence/notation.py
python3 evidence/notation.py --samples path/to/iowa
python3 skills/sound-director/scripts/notation.py input.mid my-score
python3 evidence/notation.py --pair input.mid my-score/score.musicxml
```
