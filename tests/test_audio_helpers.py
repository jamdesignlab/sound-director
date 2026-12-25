import sys
import tempfile
import unittest
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills' / 'sound-director' / 'scripts'))
import cues
import finish
import review
import rides

class AudioHelpersTests(unittest.TestCase):
    def test_cue_time_and_file_validation(self):
        for value in (-1, float('inf'), float('nan')):
            with self.subTest(value=value), self.assertRaises(ValueError):
                cues.seconds(value)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ((root / 'clip.wav').resolve()).write_bytes(b'fixture')
            self.assertEqual(cues.safe_file(root, 'clip.wav'), (root / 'clip.wav').resolve())
            with self.assertRaises(ValueError):
                cues.safe_file(root, 'missing.wav')
            with self.assertRaises(ValueError):
                cues.safe_file(root, '.')

    def test_review_requires_cross_observer_agreement(self):
        event = lambda n: {'frame': n, 'material': 'contact'}
        agreed = review.compare([[event(10)], [event(11)]], 30)
        self.assertFalse(agreed[0]['review'])
        self.assertEqual(agreed[0]['frame'], 10)
        repeated = review.compare([[event(10), event(11)], [event(10)]], 30)
        self.assertTrue(repeated[0]['review'])
        with self.assertRaises(ValueError):
            review.compare([[event(30)]], 30)

    def test_bed_merges_overlapping_windows_and_leaves_flanks(self):
        x = array('h', [10000] * 1000)
        y, report = finish.bed(x, 1000, 1, [(0.3, 0.5), (0.45, 0.6)], depth_db=6)
        self.assertEqual(len(report['windows']), 1)
        self.assertEqual(y[0], x[0])
        self.assertEqual(y[-1], x[-1])
        self.assertAlmostEqual(y[400], 5012, delta=2)
        self.assertEqual(x[400], 10000)

    def test_dialogue_separate_score_and_voice_mix(self):
        music = array('h', [10000] * 2000)
        voice = array('h', [0] * 500 + [10000] * 800 + [0] * 700)
        score, channels, report = finish.dialogue(music, 1000, 1, voice, 1, score_only=True)
        self.assertEqual(channels, 1)
        self.assertEqual(len(report['windows']), 1)
        self.assertLess(score[800], music[800])
        self.assertEqual(score[0], music[0])
        mixed, channels, _ = finish.dialogue(music, 1000, 1, voice, 1)
        self.assertEqual(channels, 1)
        self.assertEqual(mixed[800], score[800] + voice[800])
        with self.assertRaises(ValueError):
            finish.dialogue(music, 1000, 1, voice[:-1], 1)

    def test_loop_length_constant_signal_and_short_input(self):
        x = array('h', [10000] * 1500)
        result, meta = finish.loop(x, 1000, 1, 1.0)
        self.assertEqual(len(result), 1000)
        self.assertLessEqual(max(abs(v - 10000) for v in result), 1)
        self.assertAlmostEqual(meta['overlap'], .5)
        with self.assertRaises(ValueError):
            finish.loop(x, 1000, 1, 1.5)

    def test_ride_curve_checks_order_and_limits(self):
        self.assertEqual(rides.resolve([['start', -6], [1, 0]], {'start': .2}, 2, (-12, 6)), ([.2, 1.0], [-6.0, 0.0]))
        for curve in ([[1, 0], [.5, 0]], [[0, 7]], [[3, 0]]):
            with self.subTest(curve=curve), self.assertRaises(ValueError):
                rides.resolve(curve, {}, 2, (-12, 6))

if __name__ == '__main__':
    unittest.main()
