import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills' / 'sound-director' / 'scripts'))
import review

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'requires FFmpeg and ffprobe')
class ReviewExportTests(unittest.TestCase):
    def test_numbered_pages_and_frame_order_in_both_orientations(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for width, height in ((160, 96), (96, 160)):
                with self.subTest(width=width, height=height):
                    work = root / f'{width}x{height}'
                    work.mkdir()
                    for n in range(15):
                        # Red channel increases monotonically, revealing wrong frame order.
                        rgb = bytes((n * 14, 35, 80))
                        (work / f'{n:03d}.ppm').write_bytes(
                            f'P6\n{width} {height}\n255\n'.encode() + rgb * width * height)
                    movie = work / 'cut.mkv'
                    subprocess.run(['ffmpeg', '-v', 'error', '-framerate', '10', '-i',
                                    str(work / '%03d.ppm'), '-c:v', 'ffv1', str(movie)], check=True)
                    obs = work / 'obs.json'
                    obs.write_text(json.dumps([{'frame': 7, 'material': 'contact'}]))
                    out = work / 'review'
                    self.assertEqual(review.render(movie, [obs], out, radius=7, edge=160), 2)
                    data = json.loads((out / 'review.json').read_text())
                    self.assertEqual(data['frame_count'], 15)
                    self.assertEqual(data['pages']['frames-000000-000011.jpg'], list(range(12)))
                    self.assertEqual(data['pages']['frames-000012-000014.jpg'], list(range(12,15)))
                    image = work / 'decoded.ppm'
                    subprocess.run(['ffmpeg', '-v', 'error', '-i', str(out / 'frames-000000-000011.jpg'),
                                    '-frames:v', '1', str(image)], check=True)
                    w, h, pixels = review.read_frame(image)
                    cols = 4 if height > width else 3
                    self.assertEqual(w, (width + 2) * cols)
                    # Sample the middle of each picture, away from labels and JPEG boundaries.
                    reds = []
                    for n in range(12):
                        x = (n % cols) * (width + 2) + width // 2
                        y = (n // cols) * (height + 24) + height // 2
                        reds.append(pixels[(y*w+x)*3])
                    self.assertTrue(all(a < b for a, b in zip(reds, reds[1:])), reds)
                    # The first number's bright pixels occur in its dark label strip.
                    x, y = 8, height + 5
                    self.assertGreater(pixels[(y*w+x)*3], 150)

    def test_bad_ppm_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'bad.ppm'
            path.write_bytes(b'P6\n2 2\n255\nshort')
            with self.assertRaises(ValueError):
                review.read_frame(path)

if __name__ == '__main__':
    unittest.main()
