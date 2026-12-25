"""Recount the listening samples or check a MIDI against a MusicXML export locally."""
import argparse
from collections import defaultdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

DATA = Path(__file__).with_name('notation')
SCRIPTS = DATA.parents[1]/'skills'/'sound-director'/'scripts'


def metrics(tp, detections, references):
    return dict(tp=tp, fp=detections-tp, fn=references-tp,
                precision=round(tp/detections, 4) if detections else 0,
                recall=round(tp/references, 4) if references else 0,
                f1=round(2*tp/(detections+references), 4) if detections+references else 0)


def read_midi(path, pitched=True):
    import mido
    midi = mido.MidiFile(path)
    notes = []
    for track in midi.tracks:
        tick = 0
        for msg in track:
            tick += msg.time
            if msg.type == 'note_on' and msg.velocity and (not pitched or msg.channel != 9):
                notes.append((msg.note, Fraction(tick, midi.ticks_per_beat)))
    return notes


def read_xml(path):
    """Independent count of sounding attacks. Supports the exported partwise subset."""
    from defusedxml.ElementTree import parse
    notes = []
    for part in parse(path).findall('part'):
        pos = origin = shift = 0
        divisions = 1
        for measure in part.findall('measure'):
            pos = start = origin
            for item in measure:
                if item.tag == 'attributes':
                    divisions = int(item.findtext('divisions', divisions))
                    trans = item.find('transpose')
                    if trans is not None:
                        shift = int(trans.findtext('chromatic', 0)) + 12*int(trans.findtext('octave-change', 0))
                if item.tag not in ('note', 'backup', 'forward'):
                    continue
                duration = Fraction(int(item.findtext('duration', 0)), divisions)
                if item.tag == 'backup':
                    pos -= duration
                    continue
                if item.find('chord') is None:
                    start = pos
                    pos += duration
                origin = max(origin, pos, start + duration)
                pitch = item.find('pitch')
                if pitch is None or item.find('tie[@type="stop"]') is not None:
                    continue
                value = 12*(int(pitch.findtext('octave')) + 1)
                value += 'C D EF G A B'.index(pitch.findtext('step')) + int(pitch.findtext('alter', 0))
                notes.append((value+shift, start))
    return notes


def compare(midi, xml, tolerance=Fraction(1, 8)):
    """Maximum one-to-one match within a symmetric time window for each pitch."""
    ref, pred = read_midi(midi), read_xml(xml)
    timeline = defaultdict(list)
    for pitch, start in sorted(ref):
        timeline[pitch].append(start)
    indexes = defaultdict(int)
    matched = 0
    for pitch, start in sorted(pred):
        times, i = timeline[pitch], indexes[pitch]
        while i < len(times) and times[i] < start - tolerance:
            i += 1
        if i < len(times) and times[i] <= start + tolerance:
            matched += 1
            i += 1
        indexes[pitch] = i
    return metrics(matched, len(pred), len(ref))


def rerun(rows, folder):
    """Load hash-checked local files only. No network access."""
    from functools import cache
    sys.path.insert(0, str(SCRIPTS))
    import transcribe
    transcribe.load_model = cache(transcribe.load_model)
    with TemporaryDirectory() as tmp:
        for i, row in enumerate(rows):
            src = folder/row['url'].rsplit('/', 1)[-1]
            if hashlib.sha256(src.read_bytes()).hexdigest() != row['sha256']:
                raise ValueError('Recording changed at row ' + str(i))
            for mode in ['default', 'held']:
                target = Path(tmp)/f'{i}-{mode}.mid'
                try:
                    transcribe.transcribe(src, target, held=mode == 'held')
                    heard = [p for p, _ in read_midi(target)]
                except ValueError as error:
                    if not str(error).startswith(('No reliable', 'Unstable pitch')):
                        raise
                    heard = []
                if sorted(heard) != sorted(row[mode]):
                    raise ValueError(f'MIDI differs at row {i}, {mode}')


def report(rows):
    for mode in ('default', 'held'):
        print(mode, metrics(sum(r['pitch'] in r[mode] for r in rows),
                            sum(len(r[mode]) for r in rows), len(rows)))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument('--samples', type=Path, help='Directory of original Iowa AIFFs')
    group.add_argument('--pair', nargs=2, type=Path, metavar=('MIDI', 'MUSICXML'))
    args = p.parse_args()
    if args.pair:
        print(compare(*args.pair))
    else:
        for name in ('development', 'holdout'):
            rows = json.loads((DATA/(name+'.json')).read_text())
            if args.samples:
                rerun(rows, args.samples)
            print(name)
            report(rows)
