# One prompt, twelve new films

> Add sound to this video.

The candidate asks an editor to try a crowded passage with one competing sound turned down or removed. We tested whether simply making the candidate available helped. Each of 12 previously unused reserve clips kept its place in the original source list. The subjects and metadata were known before the study. No clip was replaced after production began.

## Result

The candidate missed the taste threshold. **We left the extra audition instruction and script out of the install packages.** The current skill keeps the earlier creative guidance and adds security, packaging and compatibility fixes. The [research note](research-note.pdf) shows the film results and measurement checks.

| Question | Votes | Pairs | Films | Unresolved films | Two-sided p |
| --- | ---: | ---: | ---: | ---: | ---: |
| Taste | 68 / 64 | 14 / 14 | 3 / 5 | 4 | 0.7266 |
| Picture fit | 67 / 65 | 16 / 15 | 5 / 5 | 2 | 1.0000 |

Counts show the candidate first and standard Codex second. The p-values in the table use decisive films. Under the conservative rule, taste was 3 wins against 9 other outcomes (p = .1460). Removing a single listening set left the promotion decision unchanged.

We verified 36 of 36 enabled exports and 33 of 36 standard exports. Three downloads failed during standard runs, leaving 33 playable pairs. These failures explain the delivery difference. They are insufficient evidence for a reliability advantage. Generation requests totaled 94 with the candidate and 99 without it. Requested duration was 787.0 versus 808.2 seconds. Neither count measures billing.

## Assignment

Each film received three pairs of first attempts, each in a new GPT-6.3 Astra Codex session. Within each pair the launch order was randomized. The picture, creative request, administrative text and environment description matched. The per-process [Codex skill setting](https://developers.openai.com/codex/config-reference/) enabled or disabled Sound Director. Both sides could watch the picture, call OpenAI Sound, choose their own number of takes and edit freely. No editor received cue times, sound prompts, budgets or follow-up creative input.

We kept failures. A submitted file had to decode with picture and audio and pass timing checks. A pair needed two verified exports to be judged. A download failure cannot be scored as a listening loss. The [production table](candidate-production.csv) records assigned arm, first submission, reported skill use, generation requests and retrieval attempts.

## Listening and decision rule

Matched playback used the same picture and level-matched mono audio. Four blind GPT-6.3 Astra passes per pair **per question** covered every combination of A/B label and playback order. One context judged only one question, with at most one pair per film. Each context covered up to three films. Judges were instructed to abstain if they could not hear the full clips and see the picture. Ballots were sealed by hash before decoding.

- **Taste** asked “Which recording do you prefer listening to?”
- **Picture fit** asked “Which recording fits what you see better?”

Three agreeing judgments decided a pair. Two agreeing pair results decided a film. The [counts](listening.csv) preserve splits, ties and missing votes. The primary endpoint was taste. We set the promotion rule before editing. It required a two-sided sign test below .05 favoring the candidate even if every unresolved film counted against it. That requires at least 10 taste wins out of 12. Picture-fit wins and verified deliveries each also had to equal or exceed standard Codex.

These are local development tests. We used fresh contexts of one model family, uncontrolled Sound seeds and a small group of deliberately chosen films. No independent registration or human preference rating is claimed. The launch configuration requested GPT-6.3 Astra and used OpenAI Sound. The exact internal generator build was unavailable.

## What the listeners noticed

In the cable car, rotor and scraper films, judges described whines, buzzes or revs that drew attention away from smaller changes. In the cooking and panda clips, broad scrapes and hard knocks sometimes obscured individual taps or softer scuffs. Some successful edits kept small details audible. A bird’s wingbeats left room for outdoor ambience. Whistles came through between the deer’s footsteps.

All 36 enabled sessions reported the skill. No recorded command used its optional comparison script. One editor compared an impact with and without a layer. The reports do not establish how often an editor performed the complete listening check manually. We can assess the assigned workflow, with limited evidence about the effect of that particular instruction.

## Checks on judging

- In 24 separate contexts we hid a pair of byte-identical exports among ordinary pairs. All 24 comparisons of identical files returned a tie. These controls did not enter the scores.
- In 66 comparisons that swapped playback order while holding the label fixed, the same recording won 52 times for taste and 53 times for fit. Varying the label while holding order fixed gave 54 and 55 agreements. These checks share recordings and do not represent new listeners.
- The log confirms complete media requests in the assigned order for all 264 main pair presentations. It retained independently verifiable audio and image blocks for 96 of the 528 clip presentations. A request alone cannot establish what a model heard. We kept all votes.
- A separate speech check used three blind sessions and 18 files with identical pictures. The model recovered the exact words in all nine voice-present clips and reported no speech in the other nine. This checks audibility under those conditions. It cannot verify any particular preference vote.

## Film roster

The first eight clips use the central ten seconds, the rest the central eight. Each keeps the original resolution. The soundtrack added to a scientific visualization is a creative interpretation. Source authors and organizations do not endorse the edits. The research note includes stills from F01, F07 and F12.

| ID | Silent source | Credit | Source status |
|---|---|---|---|
| F01 | [Approach to Edinburgh](https://commons.wikimedia.org/wiki/File:Flying_into_Edinburgh_01.webm) | Rose Abrams | CC0 |
| F02 | [Fjellheisen cable car](https://commons.wikimedia.org/wiki/File:Utsikt_fra_taubane,_Fjellheisen.webm) | Netha Hussain | CC0 |
| F03 | [Hand-feeding a tufted titmouse](https://commons.wikimedia.org/wiki/File:Slow_Motion_Hand-Feeding_a_Tufted_Titmouse.webm) | Equationsmith | CC0 |
| F04 | [Roe buck near Morskie Oko](https://commons.wikimedia.org/wiki/File:Kozio%C5%82_sarny_przy_drodze_do_Morskiego_Oka.webm) | Cybularny | CC0 |
| F05 | [Light-driven rotors](https://commons.wikimedia.org/wiki/File:Crookes_radiometer_and_Mendocino_rotor.webm) | Le hollandais volant | CC0 |
| F06 | [Cooking in Mazatlán](https://commons.wikimedia.org/wiki/File:Cocinando_codorniz_en_salsa_roja_con_ensalada,_Mazatl%C3%A1n,_29_de_marzo_de_2023.webm) | El Nuevo Doge | CC0 |
| F07 | [A solar limb eruption](https://science.nasa.gov/svs/a-peek-from-sdo-an-eruption-on-the-solar-limb/) | NASA Scientific Visualization Studio, Tom Bridgman and team | US public domain |
| F08 | [Hurricane Franklin](https://science.nasa.gov/svs/franklin-re-intensifies-over-the-western-atlantic/) | NASA Scientific Visualization Studio, Alex Kekesi and team | US public domain |
| F09 | [Scraper pan](https://commons.wikimedia.org/wiki/File:Scraper_pan_pickup_and_dropoff.webm) | Wikideas1 | CC0 |
| F10 | [Pandas at play](https://commons.wikimedia.org/wiki/File:Pandas_playing_640x480.ogv) | Brian Dell | Author release to public domain |
| F11 | [Rugby scrum](https://commons.wikimedia.org/wiki/File:Scrum%28rugby%29.ogv) | Snowdog | Author release to public domain |
| F12 | [Lake Eola turtle](https://commons.wikimedia.org/wiki/File:Turtle_swimming_Lake_Eola_%28Orlando%29_May_2023.webm) | Benoît Prieur | CC0 |

The [NASA SVS FAQ](https://science.nasa.gov/svs/svs-faq/) distinguishes visualizations from any licensed music. These specific source objects have no audio streams. The [CC0 dedication](https://creativecommons.org/publicdomain/zero/1.0/) and [authors' releases](https://commons.wikimedia.org/wiki/Template:PD-self) concern the source footage. The software license does not relicense the recordings or any third-party work. No creator or institution endorses this evaluation.

Local research IDs in the PDF refer to the frozen development study. The review repository contains a separate, clean distribution history. The software license covers code and documentation. See [credits](../examples/CREDITS.md) for media rights.
