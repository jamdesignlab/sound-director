"""Offline format, safety and scorer checks. No music generation or network."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'skills'/'sound-director'/'scripts'))
import notation

spec = importlib.util.spec_from_file_location('notation_metrics', ROOT/'evidence'/'notation.py')
metrics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(metrics)
TOOLS = all(importlib.util.find_spec(name) for name in
            ('mido', 'defusedxml', 'verovio', 'fontTools', 'brotli', 'pypdf', 'svg2pdf_py'))


class EvidenceTests(unittest.TestCase):
    def test_disjoint_sound_sources_and_counts(self):
        seen = set()
        for name in ('development', 'holdout'):
            rows = json.loads((metrics.DATA/(name+'.json')).read_text())
            self.assertEqual(len(rows), 36)
            for row in rows:
                self.assertNotIn(row['sha256'], seen)
                seen.add(row['sha256'])
                self.assertTrue(row['url'].startswith('https://theremin.music.uiowa.edu/'))
                self.assertLessEqual(len(row['held']), 1)
        self.assertEqual(metrics.metrics(1, 2, 1)['f1'], 0.6667)


@unittest.skipUnless(TOOLS, 'install optional notation tools')
class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_chord_tie_rest_and_tempo(self):
        import mido
        from pypdf import PdfReader
        from defusedxml import ElementTree as ET
        path = self.root/'input.mid'
        midi = mido.MidiFile(ticks_per_beat=480)
        track = midi.add_track('Test & check')
        track.append(mido.MetaMessage('time_signature', numerator=3, denominator=4))
        track.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(90)))
        for pitch, delta in [(61, 1200), (68, 0)]:
            track.append(mido.Message('note_on', note=pitch, time=delta))
        for pitch, delta in [(61, 480), (68, 0)]:
            track.append(mido.Message('note_off', note=pitch, time=delta))
        midi.save(path)
        out = self.root/'score'
        report = notation.export(path, out)
        self.assertEqual(report['notation_meter'], '3/4')
        self.assertEqual(report['notation_bpm'], 90)
        self.assertEqual(path.read_bytes(), (out/'performance.mid').read_bytes())
        xml = out/'score.musicxml'
        tree = ET.parse(xml)
        for tag in ('rest', 'tie', 'chord', 'accidental'):
            self.assertIsNotNone(tree.find('.//'+tag))
        self.assertEqual(metrics.compare(path, xml)['tp'], 2)
        self.assertEqual(len(PdfReader(out/'score.pdf').pages), 1)
        notation.export(xml, self.root/'copy')
        self.assertTrue(metrics.read_midi(self.root/'copy'/'performance.mid'))
        with self.assertRaises(FileExistsError):
            notation.export(path, out)

    def test_reject_external_reference_and_entities(self):
        for raw in (b'<!DOCTYPE x [<!ENTITY x "test">]><x>&x;</x>',
                    b'<score-partwise><part><measure><note/><image/></measure></part></score-partwise>',
                    b'<incomplete>', b'<score-partwise/>'):
            with self.assertRaises(ValueError):
                notation.checked_xml(raw)

    def test_empty_input_leaves_no_output(self):
        import mido
        path = self.root/'empty.mid'
        mido.MidiFile(type=1).save(path)
        with self.assertRaises(ValueError):
            notation.export(path, self.root/'out')
        self.assertFalse((self.root/'out').exists())
