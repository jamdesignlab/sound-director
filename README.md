# Sound Director

Turn a silent cut into a soundtrack you can still edit. This skill helps **ChatGPT and Codex** create recordings with **OpenAI Sound**, time them to the picture and keep the layers ready for your next cut.

[Same prompt, two edits](examples/Distant-lightning.mp4) · [Install](#install) · [Benchmarks](BENCHMARKS.md) · [Skill](skills/sound-director/SKILL.md)

[![Six frames of a red car passing through spray into a tunnel. Play Whitewater in 4K.](assets/whitewater.jpg)](examples/Whitewater-4K.mp4)

[**Play Whitewater · 4K · 7 seconds**](examples/Whitewater-4K.mp4) · One car, four recordings, two mixes. Listen for the motor as the car hits the water. At **3.6 seconds**, the shot repeats with a mix that follows the car. The first mix uses fixed levels. The second follows a supplied cue sheet.

## How far away is the storm?

> Add sound to this video.

That was the whole creative brief. Both editors got the same silent shot and could use OpenAI Sound as often as they chose.

[**Play Distant lightning · 16 seconds**](examples/Distant-lightning.mp4)

| Start | Version | Listen for |
| --- | --- | --- |
| 0:00 | Standard Codex | Two sharp cracks that bring the storm close. |
| 0:08 | Codex with Sound Director | A lower roll behind the light in the trees. |

Across three attempts, **11 of 12 blind GPT-6.3 Astra judgments** favored the skill for picture fit on this film. Preference for the sound itself split **6–6**. We chose this example after scoring. On [Cloth](examples/Cloth-counterexample.mp4), standard Codex won both questions.

## Try it in your browser

**Try the listening room.** Download the repository and open [`examples/index.html`](examples/index.html) locally. Switch between versions without losing your place. All four comparisons play offline. For individual files on GitHub, use **Download raw file** if a preview is unavailable.

**Make your own edit.** [Download Edit the bird](examples/Edit-the-bird.html) and open it in a browser. Drag the orange clip or mute the bird, then export a WAV. With the bird muted, every sample in the export matches the original wind track.

## Keep the take. Move the hits.

The ceramic recording had the right sound. The five detected strikes missed all eleven requested marks. The editor found a usable strike inside that recording and placed it at each mark. No new recording was needed.

[![Ceramic take one. Zero of eleven marks matched in the unedited recording and all eleven matched in both edits.](assets/ceramic.svg)](examples/Ceramic-supplied-timing.mp4)

[**Hear all three versions**](examples/Ceramic-supplied-timing.mp4) · Original at 0:00 · Sound Director at 0:08 · Independent edit at 0:16

Across **51 takes** with supplied timing, event F1 rose from **5.4%** on unedited recordings to **99.6%** with Sound Director. An independent Codex editor also reached **99.6%**. This measures timing when the marks are known. The [benchmark report](BENCHMARKS.md) covers automatic video editing, taste and failure cases separately.

**Run it yourself.** With Python and FFmpeg, `python3 evidence/replay.py` replays all 51 edits from the [original recordings](evidence/sources/) and verifies the output sample for sample. [How the replay works](evidence/REPLAY.md).

## Install

Use an account with [OpenAI Sound](https://help.openai.com/en/articles/20001764-generating-sound-in-chatgpt-and-codex) available. The skill adds editing instructions and optional local tools. It requires no separate API key.

**ChatGPT** · Download [sound-director.zip](downloads/sound-director.zip). Where [Skills](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) is enabled, choose **Skills → Add → Upload from your computer**.

**Codex** · Download and unzip [sound-director-codex.zip](downloads/sound-director-codex.zip). In the folder containing `install.py`, run `python3 install.py`. Or install from a clone with Python 3.10+ and the GitHub CLI.

```sh
gh repo clone jamdesignlab/sound-director
cd sound-director
python3 install.py
```

[Setup and updates](INSTALL.md) · [Checksums](downloads/SHA256SUMS) · [Security](SECURITY.md)

## Start with the part you care about

| You can say | What the skill helps you do |
| --- | --- |
| “Keep my voice clear when the room gets busy.” | Preserve the voice and make space under the words. |
| “Make the landing feel heavy.” | Find the contact frame, align the impact and let its tail ring. |
| “Give the game a loop I can live with.” | Find a musical return and listen through several repeats. |
| “Keep that bass take. Let a second player answer.” | Protect the approved performance and find room for a reply. |
| “I still have the voice-over. Can I get the backing back?” | Align the original layer, check the match and save a separate residual. |

There is no fixed instrument list, track count or scene template. A continuous take may be enough. When more control matters, the [timeline tools](skills/sound-director/references/timeline.md) can export a preview, separate tracks, a mix, markers and a report. The [layer tools](skills/sound-director/references/layers.md) can also estimate stems or transcribe an authorized performance locally. These steps require file and execution access.

[Music direction](skills/sound-director/references/direction.md) · [More examples](skills/sound-director/references/examples.md) · [Research note](evidence/research-note.pdf) · [Tests](TESTING.md) · [Media credits](examples/CREDITS.md)

An independent project by [JAM Design Lab](https://github.com/jamdesignlab). Code and documentation are available under the [MIT license](LICENSE). See the credits for media and research data.
