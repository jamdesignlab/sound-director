# Sound Director review media

Keep this file with the MP4s. All four use project soundtracks made with OpenAI Sound. The original third-party source audio is absent. No endorsement by the source authors is implied.

## Whitewater 4K

**Order** — Fixed levels at 0 s, guided Sound Director mix at 3.6 s. The 2160 × 3840 shot repeats once at 30 frames per second. Both mixes use the same motor, water, splash and passing-car recordings. The edit used a supplied cue sheet. This is a demonstration of the mix, separate from the single-prompt experiments.

**Picture** — An original Blender scene for this project. The README filmstrip uses frames from this render. The environment uses Poly Haven’s [Clean Asphalt](https://polyhaven.com/a/clean_asphalt), [Evening Road 01 Pure Sky](https://polyhaven.com/a/evening_road_01_puresky) and [Lichen Rock](https://polyhaven.com/a/lichen_rock) under [CC0](https://polyhaven.com/license).

## Distant lightning

**Order** — Standard Codex from 0 s, Sound Director from about 7.98 s. Both saw the same silent cut and received “Add sound to this video.” The video presents pair 1 (V14), with the original comparison's level-matched stereo and captions. The storm was selected after judging for its picture-fit difference. Across the three pairs, the skill received 11 of 12 picture-fit votes and 6 of 12 taste votes from one model across fresh contexts.

**Picture** — *Thunderstorm in McKinney, Texas 20261222*, by 매일 누군가가 도둑맞을 때마다. Trimmed, re-encoded, captioned and rescored. [Wikimedia Commons source](https://commons.wikimedia.org/wiki/File:Thunderstorm_in_McKinney,_Texas_20261222.webm) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

## Cloth counterexample

**Order** — Standard Codex from 0 s, Sound Director from 8.008 s. Pair 1 (H01) uses the same prompt and silent cut in both arms. The project’s stereo playback PCM was reconstructed and verified before AAC encoding. The archived gain-only adjustments were −0.80 dB and −1.14 dB respectively, both measuring −23.96 LUFS. Standard Codex won two of the three pairs on each listening question across the film. Picture-fit votes in the demonstrated pair were 3–1 for standard Codex and taste votes were 4–0.

**Picture** — *Visually Indicated Sounds / Greatest Hits*, source `2015-03-20-01-23-48_denoised.mp4`, from about 32.032 s. Trimmed, muted, time-rebased, resized, captioned, re-encoded and rescored. See Greatest Hits credit below.

## Ceramic supplied timing

**Order** — Unedited Sound take at 0 s, Sound Director edit at 8 s, independent Codex edit at 16 s. All three use ceramic take 1 (`r1-mat02`) from the same original recording. Generation and both editors received the same 11 contact times. The two edits reused that recording without requesting a new sound. The chart shows published contact labels and detected attacks. With the published 50 ms detector, event F1 was 0%, 100%, and 100% respectively. The comparison uses the audited audio, which already measured −28.00, −28.02, and −28.00 LUFS before packaging. No additional gain was applied. The MP4 uses AAC.

**Labels** — *Visually Indicated Sounds / Greatest Hits*, source `2015-10-03-14-00-26-534`. Eleven labels from the selected eight-second schedule are plotted with the audit’s detected times. The chart contains no source picture. See Greatest Hits credit below.

## Greatest Hits credit

*Visually Indicated Sounds / Greatest Hits* (CVPR 2016) by Andrew Owens, Phillip Isola, Josh McDermott, Antonio Torralba, Edward H. Adelson, and William T. Freeman. [Project and source archive](https://andrewowens.com/vis/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Edit the bird

The offline editor uses the two original effects from the first Sound Director submission for the Bellevue Canyon film. The silent, trimmed preview is a 960 × 540 transcode of [Extemporalist’s time-lapse](https://commons.wikimedia.org/wiki/File:Timelapse_of_Clouds_over_Bellevue_Canyon.webm) under [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The 48 kHz stereo layers are embedded in the file. Only this demonstration contains the scene’s edit positions.

SHA-256 for `Edit-the-bird.html` is `c429ee505b5ff616bcda0fc8033478cf407d833d3eabb477c7ec9025db209c90`.

## Research data and media

The [timing records](../evidence/timing.json), [source manifest](../evidence/sources/manifest.json) and [ceramic chart](../assets/ceramic.svg) use 122 contact labels from 17 selected Greatest Hits schedules under the attribution above. We grouped and reformatted the times, repeated them for three takes and added measurements. The [annotation archive](https://huggingface.co/datasets/junhob/v2a-onset-audit/tree/8664c7edf3fd09872406a9044fdcfdebd49df6bf) supplies the labels. The [51 FLACs](../evidence/sources/) contain original project recordings made with OpenAI Sound. No Greatest Hits audio is included.

The code license covers the software and documentation. Original recordings, renders and presentation media are supplied for listening and verification. Third-party assets and annotations retain their own licenses.

## SHA-256

| MP4 | SHA-256 |
| --- | --- |
| Whitewater-4K.mp4 | `6039e335abf809b81f511b6f4af19f523b9a697169cc66127edbc4e5a57a02a9` |
| Distant-lightning.mp4 | `df9ca1c45ee10831dcd004b3177fdefe926ef3c421696c34482bd18366c146e6` |
| Cloth-counterexample.mp4 | `6062a850d35bcef355526015d0519a89e89c07b0662826b2f04746edf4789921` |
| Ceramic-supplied-timing.mp4 | `099b67d0a09abf99323a784403618d5283ad6689a7df9d729a03a203e78d1fa8` |
