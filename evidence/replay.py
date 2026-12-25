#!/usr/bin/env python3
"""Replay the shipped contact editor against the archived timed Sound takes."""
import argparse
from array import array
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parent
SOURCES = ROOT / 'sources'
SCRIPTS = ROOT.parent / 'skills/sound-director/scripts'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pcm(path):
    with wave.open(str(path), 'rb') as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth(), f.getnframes()) != (48000, 2, 2, 384000):
            raise ValueError('Unexpected WAV format')
        data = f.readframes(f.getnframes())
    if len(data) != 384000 * 4:
        raise ValueError('Truncated WAV')
    return data


def match_gain(data, gain):
    samples = array('h')
    samples.frombytes(data)
    if sys.byteorder != 'little':
        samples.byteswap()
    scale = 10 ** (gain / 20)
    result = array('h', (round(v * scale) for v in samples))
    if sys.byteorder != 'little':
        result.byteswap()
    return result.tobytes()


def run(scratch):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(SCRIPTS))
    import cues
    import finish
    if any(Path(m.__file__).resolve().parent != SCRIPTS.resolve() for m in (cues, finish)):
        raise ValueError('Unexpected editor module')
    manifest = json.loads((SOURCES / 'manifest.json').read_text())
    expected = {f'direct-r{r}-mat{n:02d}' for r in range(1, 4) for n in range(1, 18)}
    if set(manifest) != expected:
        raise ValueError('Unexpected source membership')
    matches = 0
    failures = []
    for key, row in sorted(manifest.items()):
        if not re.fullmatch(r'direct-r[1-3]-mat(?:0[1-9]|1[0-7])', key):
            raise ValueError('Invalid source name')
        source = SOURCES / (key + '.flac')
        if source.is_symlink() or digest(source.read_bytes()) != row['file_sha256']:
            raise ValueError('Source file mismatch ' + key)
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            wav = Path(tmp) / 'source.wav'
            out = Path(tmp) / 'edited.wav'
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-n', '-protocol_whitelist',
                            'file', '-i', str(source), '-map', '0:a:0', '-map_metadata', '-1',
                            '-c:a', 'pcm_s16le', str(wav)], check=True)
            raw = pcm(wav)
            if digest(raw) != row['source_pcm_sha256']:
                raise ValueError('Decoded source mismatch ' + key)
            samples, rate, channels = finish.read(wav)
            edited, _ = cues.layer_contact(samples, rate, channels, row['targets'], 8.)
            finish.write(out, edited, rate, channels)
            matched = match_gain(pcm(out), row['gain_db'])
            if digest(matched) == row['matched_pcm_sha256']:
                matches += 1
            else:
                failures.append(key)
    print(f'{matches}/{len(manifest)} matched PCM hashes')
    if failures:
        print('Mismatch: ' + ', '.join(failures))
        return 1
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scratch', type=Path, help='Existing directory for temporary WAV files')
    args = parser.parse_args()
    raise SystemExit(run(args.scratch))
