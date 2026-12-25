# Sound Director

**Give a silent video a soundtrack. Keep every sound you might want to change.**

Sound Director is a skill for ChatGPT and Codex. Describe what you want to hear in plain language. [OpenAI Sound](https://help.openai.com/en/articles/20001764-generating-sound-in-chatgpt-and-codex) makes the recordings. Sound Director helps place them in the scene, balance the mix and save the parts.

[Get it for ChatGPT](downloads/sound-director.zip) · [Get it for Codex](downloads/sound-director-codex.zip) · [How to install](#get-started)

## What did a train sound like in 1896?

[![Three frames from Black Diamond Express. Workers step aside as a steam locomotive approaches the camera. Click to watch with sound.](assets/train.jpg)](examples/Black-Diamond-Express.mp4)

**[▶ Watch Black Diamond Express · 23 seconds](examples/Black-Diamond-Express.mp4)**

Turn the sound on. First you hear the workers. A whistle gives them a reason to move. At **18 seconds**, the engine fills the frame. Then the wheels take over.

The film was silent. We built a new soundtrack for it with Sound Director. We could move the whistle and leave every footstep in place. [See how the train was scored](examples/train.md).

## What else can you make?

[![A red car throws up a sheet of water and disappears into a tunnel. Click to watch Whitewater.](assets/whitewater.jpg)](examples/Whitewater-4K.mp4)

**[▶ Whitewater · 4K · 7 seconds](examples/Whitewater-4K.mp4)**

Follow the engine through the spray. Listen for the moment the open road turns into a tunnel.

**[▶ Distant lightning · 8 seconds](examples/Distant-lightning.mp4)**

A flash lights up the trees. The low roll behind it tells you how far away the storm is. The entire request was *“Add sound to this video.”*

**[Try editing a sound yourself](examples/Edit-the-bird.html)**

Download the file and open it in a browser. Drag the bird call, mute it or save a WAV. The wind keeps blowing.

All three films feature the Sound Director mix. If GitHub shows a file page, choose **Download raw file** to play it. You can also [open the gallery](examples/index.html) after downloading the repo.

## Start with one sentence

| What you have | What to ask |
| --- | --- |
| A phone video | “Keep my voice clear. Let the crowd swell when I turn the camera around.” |
| A game | “Make a quiet forest loop. Give me the footsteps separately so the game can trigger them.” |
| A bass line | “Keep my take. Add a piano that answers in the gaps.” |
| A recorded melody | “Give me editable notes, a score I can change and a page I can print.” |

For a melody, **MIDI** lets you change notes and instruments. **MusicXML** opens in a score editor. **PDF** goes on the music stand. A clear solo recording works best. Check the notes by ear before sharing. [How the music tools work](skills/sound-director/references/notation.md).

## Get started

1. **Install the skill.** In ChatGPT, download [the skill ZIP](downloads/sound-director.zip) and choose **Skills → Add → Upload from your computer** where available. In Codex, unzip [the Codex package](downloads/sound-director-codex.zip) and run `python3 install.py` in the extracted folder.
2. **Attach your clip or recording.** Use a project you have permission to edit.
3. **Ask for the moment you care about.** Try *“Use Sound Director. Make the landing feel heavy, then let the room go quiet.”*

New recordings require Sound access. Mixing and sheet music use optional local tools and need file execution. [Setup and updates](INSTALL.md) · [Security](SECURITY.md) · [Checksums](downloads/SHA256SUMS)

## How we checked it

We tested timing, listening preferences and note accuracy separately. On four MIDI arrangements, the score export matched all **1,673 pitched note starts** within the stated timing tolerance. Transcribing audio is harder. On 36 new recordings of one sustained note each, the single-note option matched **30** labeled pitches.

[Note accuracy and mistakes](evidence/notation/README.md) · [Sound and timing results](BENCHMARKS.md) · [Run the tests](TESTING.md) · [Read the skill](skills/sound-director/SKILL.md)

An independent project by [JAM Design Lab](https://github.com/jamdesignlab). [MIT license](LICENSE) · [Film, sound and data credits](examples/CREDITS.md)
