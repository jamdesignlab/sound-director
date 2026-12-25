"""Quantize a copy of the MIDI note events for a concert-pitch MusicXML score."""
from collections import defaultdict, deque
from statistics import median
import xml.etree.ElementTree as ET
import mido


def add(node, tag, value=None, **attrs):
    child = ET.SubElement(node, tag, attrs)
    if value is not None:
        child.text = str(value)
    return child


def events(midi, grid, bpm):
    parts, meters, tempos = {}, {}, {}
    count = 0
    for index, track in enumerate(midi.tracks):
        pending = defaultdict(deque)
        tick = 0
        for e in track:
            tick += e.time
            if tick > midi.ticks_per_beat * 10000:
                raise ValueError('Split long passages before engraving.')
            # Recordings use the transcription engine's reference tempo. Re-map
            # seconds to the requested musical pulse only in the notation copy.
            step = round(tick * grid / midi.ticks_per_beat * (bpm / 120 if bpm else 1))
            if e.type == 'time_signature':
                meters[step] = (e.numerator, e.denominator)
            elif e.type == 'set_tempo':
                if not e.tempo:
                    raise ValueError('Invalid tempo.')
                tempos[step] = round(mido.tempo2bpm(e.tempo), 3)
            elif e.type == 'note_on' and e.velocity:
                pending[e.channel, e.note].append(step)
            elif e.type in ('note_off', 'note_on') and pending[e.channel, e.note]:
                onset = pending[e.channel, e.note].popleft()
                key = (index, e.channel)
                parts.setdefault(key, defaultdict(list))[onset, max(onset + 1, step)].append(e.note)
                count += 1
        if any(pending.values()):
            raise ValueError('Close unfinished MIDI notes before exporting.')
    if not 0 < count <= 50000 or len(parts) > 48:
        raise ValueError('Supply a passage with notes, up to 50,000 attacks and 48 parts.')
    return parts, meters, tempos, count


def voices(chords):
    """Keep simultaneous notes with the same duration together. Separate overlaps."""
    lanes = []
    for (start, end), pitches in sorted(chords.items()):
        for lane in lanes:
            if lane[-1][1] <= start:
                break
        else:
            lane = []
            lanes.append(lane)
        lane.append((start, end, sorted(pitches)))
    return lanes


def emit(bar, start, end, pitches, voice, grid, drum, left=False, right=False):
    """Spell durations, adding ties at bar lines and across split values."""
    names = ('whole', 'half', 'quarter', 'eighth', '16th', '32nd')
    lengths = [(grid*4 >> i, name) for i, name in enumerate(names) if grid*4 % (2**i) == 0]
    while start < end:
        length, name = next(((size, typ) for size, typ in lengths
                             if size <= end-start and start % size == 0), (1, 'eighth'))
        triplet = grid == 3 and length == 1
        ties = (['stop'] if left else []) + (['start'] if right or start+length < end else [])
        for index, pitch in enumerate(pitches or [None]):
            note = add(bar, 'note')
            if index:
                add(note, 'chord')
            if pitch is None:
                add(note, 'rest')
            elif drum:
                unpitched = add(note, 'unpitched')
                add(unpitched, 'display-step', 'C')
                add(unpitched, 'display-octave', 5)
            else:
                tone = add(note, 'pitch')
                letter = 'CCDDEFFGGAAB'[pitch % 12]
                add(tone, 'step', letter)
                if pitch % 12 in (1, 3, 6, 8, 10):
                    add(tone, 'alter', 1)
                add(tone, 'octave', pitch // 12 - 1)
            add(note, 'duration', length)
            if pitches:
                for kind in ties:
                    add(note, 'tie', type=kind)
            add(note, 'voice', voice)
            add(note, 'type', name)
            if triplet:
                ratio = add(note, 'time-modification')
                add(ratio, 'actual-notes', 3)
                add(ratio, 'normal-notes', 2)
            if drum and pitches:
                add(note, 'notehead', 'x')
            if pitches and ties:
                symbols = add(note, 'notations')
                for kind in ties:
                    add(symbols, 'tied', type=kind)
        start += length
        left = True


def accidentals(bar):
    """Make sharps and cancellations explicit for score readers."""
    state = {}
    notes = []
    pos = start = 0
    for item in bar:
        if item.tag == 'backup':
            pos -= int(item.findtext('duration'))
        if item.tag != 'note':
            continue
        if item.find('chord') is None:
            start = pos
            pos += int(item.findtext('duration'))
        if item.find('pitch') is not None:
            notes.append((start, item))
    for _, note in sorted(notes, key=lambda pair: pair[0]):
        name = (note.findtext('pitch/step'), note.findtext('pitch/octave'))
        sharp = note.find('pitch/alter') is not None
        if note.find("tie[@type='stop']") is not None:
            continue
        if state.get(name, False) != sharp:
            mark = ET.Element('accidental')
            mark.text = 'sharp' if sharp else 'natural'
            note.insert(list(note).index(note.find('type'))+1, mark)
            state[name] = sharp


def write_score(path, dest, grid, title, bpm=None, meter=None):
    if path.stat().st_size > 8_000_000:
        raise ValueError('Split long MIDI files before engraving.')
    midi = mido.MidiFile(path)
    if midi.type == 2 or midi.ticks_per_beat <= 0:
        raise ValueError('Use synchronous MIDI with a beat time base.')
    parts, meters, tempos, count = events(midi, grid, bpm)
    if meter:
        n, d = map(int, meter.split('/'))
    else:
        n, d = meters.get(0, (4, 4))
        if any(value != (n, d) for value in meters.values()):
            raise ValueError('Split the MIDI at meter changes before engraving.')
    if not 1 <= n <= 32 or d not in (1, 2, 4, 8, 16, 32) or (n*grid*4) % d:
        raise ValueError('Choose a time signature and grid with a whole number of steps per bar.')
    span = n*grid*4//d
    end = max(stop for chords in parts.values() for _, stop in chords)
    if ((end + span-1)//span)*len(parts) > 5000:
        raise ValueError('Split the score into shorter sections.')
    if bpm:
        tempos = {0: bpm}
    tempos.setdefault(0, 120)
    root = ET.Element('score-partwise', version='4.0')
    add(root, 'movement-title', title)
    names = add(root, 'part-list')
    for i, ((track, channel), chords) in enumerate(parts.items(), 1):
        drum = channel == 9
        label = midi.tracks[track].name.strip() or ('Percussion' if drum else f'Part {i}')
        label = ''.join(c for c in label if c.isprintable())[:38]
        add(add(names, 'score-part', id=f'P{i}'), 'part-name', label)
        part = add(root, 'part', id=f'P{i}')
        bass = median(p for ps in chords.values() for p in ps) < 60
        lanes = voices(chords)
        if len(lanes) > 64:
            raise ValueError('Split very dense overlaps into separate tracks.')
        offsets = [0]*len(lanes)
        for number, at in enumerate(range(0, end, span), 1):
            bar = add(part, 'measure', number=str(number))
            if at == 0:
                attr = add(bar, 'attributes')
                add(attr, 'divisions', grid)
                time = add(attr, 'time')
                add(time, 'beats', n)
                add(time, 'beat-type', d)
                clef = add(attr, 'clef')
                add(clef, 'sign', 'percussion' if drum else 'F' if bass else 'G')
                add(clef, 'line', 3 if drum else 4 if bass else 2)
            if i == 1:
                for point, rate in sorted(tempos.items()):
                    if at <= point < at+span:
                        direction = add(bar, 'direction', placement='above')
                        metronome = add(add(direction, 'direction-type'), 'metronome')
                        add(metronome, 'beat-unit', 'quarter')
                        add(metronome, 'per-minute', f'{rate:g}')
                        if point > at:
                            add(direction, 'offset', point-at)
                        add(direction, 'sound', tempo=f'{rate:g}')
            for j, lane in enumerate(lanes):
                if j:
                    add(add(bar, 'backup'), 'duration', span)
                cursor = 0
                while offsets[j] < len(lane):
                    start, stop, pitches = lane[offsets[j]]
                    if start >= at+span:
                        break
                    emit(bar, cursor, start-at, [], j+1, grid, drum)
                    cursor = min(span, stop-at)
                    emit(bar, max(0, start-at), cursor, pitches, j+1, grid, drum,
                         start < at, stop > at+span)
                    if stop > at+span:
                        break
                    offsets[j] += 1
                emit(bar, cursor, span, [], j+1, grid, drum)
            accidentals(bar)
    ET.indent(root)
    ET.ElementTree(root).write(dest, encoding='utf-8', xml_declaration=True)
    return dict(midi_attacks=count, quarter_divisions=grid, notation_meter=f'{n}/{d}',
                notation_bpm=tempos[0], percussion=any(ch == 9 for _, ch in parts))
