# Start with Sound Director

Use this [skill](skills/sound-director/SKILL.md) in ChatGPT or Codex with OpenAI Sound available. Review the files before installing. They contain instructions and optional local editing tools. The archive has no media, model weights, API key, installer hooks or background service.

**ChatGPT.** Where Skills is enabled, open Skills, select Add, then Upload from your computer. Choose the single-folder `sound-director.zip` skill package. If your interface asks for an unpacked folder, extract that archive and choose `sound-director`. [Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)

Use Work with higher reasoning enabled for Sound in ChatGPT. Sound access and permission to upload a custom skill are separate. If a workspace limits file execution, the instructions can still guide the recording. Confirm that you can run the local tools before requesting an editable export.

**Codex.** Unzip `sound-director-codex.zip`. From the directory containing `install.py`, run `python3 install.py` with Python 3.10 or later. To update an existing copy run `python3 install.py --update`. Different files are backed up first. A fresh installation uses [the user skills directory](https://developers.openai.com/codex/skills/) at `~/.agents/skills`. The installer honors an explicit `CODEX_HOME` or an existing copy under `~/.codex/skills`. Use `--skills-dir` for a custom path. Alternatively copy the entire `skills/sound-director` folder into a supported skills directory. Restart Codex if discovery is delayed.

Try “Use Sound Director on this cut. Keep my voice, hit the landings, then let the room go quiet.” If the clip has no audio, say what should stay silent. For a jam, describe the feeling or share an authorized recording.

New recordings use [OpenAI Sound](https://help.openai.com/en/articles/20001764-generating-sound-in-chatgpt-and-codex). Local editing requires file access and command execution. See [timing](skills/sound-director/references/timeline.md) and [existing layers](skills/sound-director/references/layers.md) for individual dependencies. The core prompt guidance works without those scripts. No runtime installs or background downloads occur on activation.

**Removal.** In ChatGPT, manage the skill from Skills. In Codex, remove just the installed `sound-director` folder from the path the installer printed. If you updated an earlier copy, the installer printed the path to its backup. Move the backup back under the original name to restore it. Removing the skill leaves your projects, separate Python environments and any optional downloaded weights in place.
