# Editable picture sound

Work on copies with Python 3.10+, FFmpeg and ffprobe. Run from the skill folder. Keep the sheet with its sources. Check every source path before rendering a shared sheet. Use only approved files. All times are seconds from picture start, unless a frame number is requested. The tools edit existing sound. Use Sound for new recordings.

## Repeated action

Use the supplied edit list or watch the footage frame by frame. Record visible contacts in order. Example observations in `marks.json` could be `[{"frame":18,"material":"latch"},{"frame":61,"material":"latch"}]`. Frames start at zero. Use the actual frame numbers and sounds for this cut.

```sh
python3 scripts/cues.py spot cut.mp4 cues.json marks.json --sound latch=latch.wav
python3 scripts/cues.py render cues.json edit
```

Repeat `--sound` for each material. Multiple observation files are optional. They must agree on order and be within one frame. The tool resolves presentation timestamps, including variable frame rates. Review the generated sheet. For a new cut, repeat the observation step and reuse the files. A mark from the old picture may no longer apply.

Solo one hit through its decay before repeating it. If a timed take already has a clean hit, reuse it. When an extra sound repeats, select a cleaner attack or set `offset` and `source_end` around the intended gesture. Preserve real rebounds and ringing.

For a timing check on one dry role, run `python3 scripts/check_contacts.py edit/latch.wav edit/report.json --role latch` with NumPy, SciPy and SoundFile. Or pass a JSON list of independently confirmed seconds instead of the report and role. Inspect extra and missed attacks, especially at a cut. The default window is 50 ms. Use `--rapid` to inspect close hits. Peaks can split a scrape or miss a soft onset. Listen before changing the edit. A report checks playback against the plan. It cannot verify the plan against the picture.

For an uncertain contact, run `python3 scripts/review.py cut.mp4 review marks.json` with FFmpeg installed. With multiple observations, append the other files. The numbered sheets focus on missing or conflicting marks. Use `--all` to check every proposed mark. Compare relative motion as the camera moves. Check for actions everyone missed at speed. Resolve the evidence into a new observation file, then run `spot` on it. A cut or pause alone may have no sound.

## Full mix

`python3 scripts/cues.py scan cut.mp4 cues.json` starts an empty sheet with timing and candidate cuts. A cut is only a visual change. Identify the actions yourself. Edit the JSON before rendering. For audio alone replace `picture` with the target `seconds`.

```json
{
  "picture": "cut.mp4",
  "marks": {"near": 1.2, "far": 3.4},
  "tracks": [
    {"role": "room", "file": "room.wav", "db": -8},
    {"role": "door", "file": "door.wav", "at": ["near", "far"], "placement": "contact"}
  ],
  "rides": {
    "door": {
      "db": [["near", 0], ["far", -7]],
      "balance": [["near", -0.3], ["far", 0.2]],
      "lowpass_hz": 2400,
      "filtered": [["near", 0], ["far", 0.6]]
    }
  }
}
```

- Put a file at `at`, a mark or second, or a list to repeat it. Start mode aligns the beginning unless `offset` gives a source time to align, including its lead-in. Optional `duration` limits the length read from the file start. Check boundary cuts by ear.
- Contact mode selects one isolated effect and aligns its attack. Give a confirmed `offset` to override detection. If a quiet gap is flagged, hear the isolated gesture and its closest repeat. For an unwanted second hit, give `offset` and `source_end` in source seconds to keep just that interval. Preserve a real multi-part action. Keep distinct performances and continuous audio in start mode.
- When fast repeats should ring over each other, use `"placement": "overlap"` on a confirmed isolated sound. Check any boundary trims listed in the report. Keep separate unrelated actions out of that source.
- For a bed expected to stay audible, add `"continuous": [[start, end]]` with the actual numbers in source seconds. Check any `review` messages before lifting quiet files. Intentional silence, very short clicks and distant textures may trigger an advisory. The check changes no audio.
- Original picture audio stays on `production` by default. Use `original_db` for gain. Set `keep_original` to false only for an intentional replacement. Use lowercase role names. Never send a sheet from elsewhere to the tool without checking the file paths.
- Optional rides linearly interpolate ordered time/value pairs. Balance runs from −1 left to +1 right. Filtered runs from 0 dry to 1 low-passed. Hold the first and last values outside the points. Rides need NumPy and SoundFile. Filtering adds SciPy.

Run `python3 scripts/cues.py render cues.json edit` into a fresh directory. Expect a 48 kHz mix, aligned WAVs with the same headroom trim, markers and a report. For compatible picture streams it also makes an MP4 review copy. Check the first and last frames and the encoded audio. Use the WAVs for further editing.

## Continuous effects

For small timing changes within one environmental recording, listen for each real event. Write `pairs.json` as an ordered list of [recording second, picture second] pairs, for example `[[1.41,1.5],[3.82,3.7]]`. Keep both columns strictly increasing and inside the respective durations. Boundaries are automatic.

```sh
python3 scripts/conform.py take.wav pairs.json aligned.wav
```

Requires NumPy and SoundFile. Add `--seconds` for a changed duration. Speed and pitch move together between marks, returning to normal speed at each mark. Use only for effects where that is acceptable. Preserve voices and tuned music. If it sounds bent, separate the events or make a smaller change.
