# Security and privacy

## What runs

The skill is text plus optional local scripts. Installing it copies files. The installer needs no network access, secret, login, background process or administrator access. It checks the copy and saves a backup before replacing an existing installation when you pass `--update`. The two [downloads](downloads/) exclude study media and data.

Using Sound or analyzing a video in ChatGPT or Codex involves the corresponding product and its data settings. Share only material you are authorized to use. The local editing helpers do not upload recordings. Installing optional Python packages contacts the selected package index. The optional `separate.py --setup` command retrieves [one model revision](https://huggingface.co/rostrumstudios/umxhq/tree/6fbcfeab53e846b0fdbf4ae94ea5217453f785b9) over HTTPS, limits redirects, time and size, and checks SHA-256 before installing and loading the file.

Supplied MIDI files are copied byte for byte and can include names, lyrics or other private metadata. Check every export before sharing. Use trusted scores. The notation importer accepts uncompressed partwise XML, blocks external links and entities, and renders locally.

## Use on your machine

- Check the skill and any scripts before running them. Compare downloads against [SHA256SUMS](downloads/SHA256SUMS) from a trusted copy of the repository. A checksum detects changes relative to that copy.
- Use current trusted builds of Python, FFmpeg, ffprobe and curl. The helpers find programs using your PATH. Run them in an ordinary account and keep untrusted executable directories out of PATH.
- Inspect incoming cue sheets, observation files, playlists and project media. The editor supports references to local files outside the project folder. FFmpeg inputs are restricted to the file protocol. That still allows local file access. Use a separate restricted environment for unfamiliar material.
- Write to a new output directory. Check exported media and reports before sharing. Cue renders suppress automatic metadata and chapter copying, but copied video streams can contain their own information. Images, speech, filenames, cue names and reports can identify people or projects. Keep continuation state, unpublished work and local logs private.

## Review record

The December 2026 review used Gitleaks 8.30.1, Bandit 1.9.4 and pip-audit 2.10.1. Gitleaks reported no secrets. Bandit reported low-severity findings for subprocess and XML imports. We reviewed executable lookup, argument lists and XML handling. The standard XML library constructs output trees. Input parsing uses defusedxml. The calls launch local programs without a command shell. The four [macOS package snapshots](requirements/README.md) returned no known vulnerabilities and no skipped packages at review time. Results reflect the checked files, versions and advisory databases at that time. They do not cover future changes, remote services or system-installed binaries.

To repeat the checks from the repository root with those tools installed, run

```sh
gitleaks dir . --redact=100 --max-archive-depth=2
gitleaks git . --redact=100 --max-archive-depth=2
bandit -r skills tests evidence install.py package_skill.py
for f in requirements/macos-arm64/*.txt
do
  pip-audit --disable-pip --require-hashes -r "$f"
done
```

Bandit can exit with a nonzero status for low-severity findings. Review each result.

## Reporting a concern

Use GitHub’s private vulnerability reporting option if it is enabled, or contact the maintainer privately. Include the affected version, impact and a minimal reproduction with sensitive details removed. Keep credentials and private media out of issues.
