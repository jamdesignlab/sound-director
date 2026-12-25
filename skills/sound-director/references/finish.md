# Choosing and finishing a take

Use the request, approved files and current cue sheet. Keep the brief, settings and chosen take together for revisions. Keep Sound continuation files private and paired with the untouched originals.

## Choose by ear

Start with what the listener should notice. For intimacy, bring out the player's touch. For urgency under speech, leave room between attacks. If the lead masks a word, try a different register or a simpler part.

When a take misses the brief, name the moment and change only what got in the way. If the user wants options or the lead feels wrong, audition another instrument within budget. Hold the rest of the request steady and compare at equal loudness. Keep an approved part.

Keep voices dry and separate. If Sound is unavailable, explain the dependency. Never replace a failed or blocked job with another generator.

## Edit a copy

Keep what works. Leave the original intact. Use the local helper on mono or stereo PCM16 WAVs with Python 3. Run `python3 scripts/finish.py --help` from this skill. Get times in seconds from the user or media.

- **Check** with `inspect INPUT`. Confirm attacks by ear, including soft lead-ins.
- **Place** one nonmusical effect with `spot INPUT OUTPUT --at TIMES... --duration SECONDS`. Listen after any flagged quiet gap. Preserve a natural tail. Use `--source-at` for a manual contact and optionally `--source-end` to exclude an extra hit. Both are source times.
- **Mix speech** with `dialogue SCORE VOICE OUTPUT` when you have aligned dry tracks of the same duration and sample rate. Set their intended levels first. The command follows the voice and leaves space between phrases. Use `--score-only` for a separate music stem. If every word already reads clearly, keep the existing balance.
- **Follow a cue sheet** with `bed INPUT OUTPUT --under START END`. Repeat for more lines. Use `--depth-db` for explicit attenuation. The default estimates a dip from nearby music and can go too far. Use `--keep-present` only on confirmed audible sustain. Respect silence. Use `--settle` to taper a hot ending on a finite cue. A fade cannot supply a missing resolution.
- **Loop** continuous ambience with `loop INPUT OUTPUT --duration SECONDS`. Supply extra overlap. For stationary textures, `--steady` can soften recurring taps and surges. Preserve motion and musical downbeats.

Listen through the voice entry, return and end. Check several loop wraps for clicks, gaps and pulses. Verify sync and true peak after encoding. Deliver the requested files and identify any unchecked details.
