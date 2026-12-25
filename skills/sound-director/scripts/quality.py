"""Optional source checks before gain, repetition or mixing. Requires FFmpeg."""
from array import array
import math
from operator import mul
from pathlib import Path
import subprocess
import sys


def _levels(path):
    """10 ms RMS in dBFS, combining channel powers so opposite phases survive."""
    args = ['ffmpeg', '-nostdin', '-v', 'error', '-protocol_whitelist', 'file',
            '-i', str(Path(path).resolve(strict=True)),
            '-map', '0:a:0', '-ar', '48000', '-ac', '2', '-f', 's16le', '-']
    with subprocess.Popen(args, stdout=subprocess.PIPE) as proc:
        while data := proc.stdout.read(480 * 2 * 2):
            samples = array('h', data)
            if sys.byteorder == 'big':
                samples.byteswap()
            power = sum(map(mul, samples, samples)) / len(samples)
            yield 10 * math.log10(max(power, 1e-6) / 32768**2)
        if proc.wait():
            raise subprocess.CalledProcessError(proc.returncode, args)


def check_source(path, *, attack=False, continuous=()):
    """Return listening prompts. Supply source-time (start, end) pairs in seconds.

    Use attack for a hit expected to have some body. Mark only intervals expected
    to sustain sound. Leave intentional pauses, approaches and fades unmarked.
    """
    spans = []
    for start, end in continuous:
        if not 0 <= start < end < math.inf:
            raise ValueError('Expected finite source times with 0 <= start < end.')
        spans.append((round(start * 100), round(end * 100)))
    levels = list(_levels(path))
    loudest = max(levels, default=-math.inf)
    if loudest < -65:
        return ['Near-empty take. No 10 ms block reaches -65 dBFS RMS.']
    notes = []
    if attack and sum(v >= loudest - 30 for v in levels) <= 3:
        at = levels.index(loudest) / 100
        notes.append(f'Possible isolated spike near {at:.2f}s. Check the attack and decay.')
    if spans:
        # Compare with sustained energy elsewhere in this take, ignoring peaks.
        floor = max(-80, sorted(levels)[int(.9 * len(levels))] - 22)
        for start, end in spans:
            if end > len(levels):
                notes.append(f'Expected sound through {end/100:.2f}s extends beyond the take.')
            run = longest = stop = 0
            for i in range(start, min(end, len(levels))):
                run = run + 1 if levels[i] < floor else 0
                if run > longest:
                    longest, stop = run, i + 1
            if longest >= 50:
                notes.append(f'Possible gap at {(stop-longest)/100:.2f}–{stop/100:.2f}s. '
                             'Check for missing sustained sound.')
    return notes
