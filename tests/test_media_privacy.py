import csv
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills' / 'sound-director' / 'scripts'))
import cues
import quality


def cmd(*args):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True, text=True)


def probe(path):
    return json.loads(cmd('ffprobe', '-v', 'error', '-show_format', '-show_streams',
                          '-show_chapters', '-of', 'json', path).stdout)


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'requires FFmpeg and ffprobe')
class MediaPrivacyTests(unittest.TestCase):
    def test_render_strips_source_metadata_preserves_media_and_escapes_markers(self):
        with tempfile.TemporaryDirectory(prefix='sound-privacy-') as tmp:
            base = Path(tmp)
            raw = base / 'raw.wav'
            with wave.open(str(raw), 'wb') as out:
                out.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
                out.writeframes(b''.join(struct.pack('<h', round(3500 * math.sin(2 * math.pi * 137 * i / 48000)))
                                         for i in range(48000)))
            sound = base / 'source.wav'
            cmd('ffmpeg', '-v', 'error', '-i', raw, '-metadata', 'title=PRIVATE_AUDIO_MARKER', sound)
            meta = base / 'chapters.txt'
            meta.write_text(';FFMETADATA1\ntitle=PRIVATE_CONTAINER_MARKER\n'
                            '[CHAPTER]\nTIMEBASE=1/1000\nSTART=0\nEND=900\ntitle=PRIVATE_CHAPTER_MARKER\n')
            video = base / 'source.mp4'
            cmd('ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=c=blue:s=160x96:r=10:d=1',
                '-i', sound, '-f', 'ffmetadata', '-i', meta, '-map', '0:v', '-map', '1:a',
                '-map_metadata', '2', '-map_chapters', '2', '-metadata:s:v:0',
                'handler_name=PRIVATE_VIDEO_MARKER', '-metadata:s:a:0',
                'handler_name=PRIVATE_STREAM_MARKER', '-c:v', 'mpeg4', '-c:a', 'aac', video)
            source_data = json.dumps(probe(video)) + json.dumps(probe(sound))
            for marker in ('PRIVATE_CONTAINER_MARKER', 'PRIVATE_CHAPTER_MARKER',
                           'PRIVATE_VIDEO_MARKER', 'PRIVATE_STREAM_MARKER', 'PRIVATE_AUDIO_MARKER'):
                self.assertIn(marker, source_data)
            sheet = base / 'sheet.json'
            sheet.write_text(json.dumps({'picture': str(video), 'tracks': [{'role': 'effect', 'file': str(sound)}],
                                         'marks': {'=SUM(1,2)': .1, '  +formula': .2,
                                                   'comma,"quote"': .3, '@call': .4, '-value': .5}}))
            dest = base / 'export'
            report = cues.render(sheet, dest)
            self.assertEqual(report['frames'], 48000)
            self.assertIn('production', report['tracks'])
            self.assertIn('effect', report['tracks'])
            for filename in ('mix.wav', 'production.wav', 'effect.wav', 'preview.mp4'):
                info = probe(dest / filename)
                self.assertEqual(info['chapters'], [])
                text = json.dumps(info)
                self.assertNotIn('PRIVATE_', text, filename)
                audios = [s for s in info['streams'] if s['codec_type'] == 'audio']
                self.assertEqual(len(audios), 1, filename)
                if filename.endswith('.wav'):
                    self.assertEqual(int(audios[0]['duration_ts']), 48000)
                    self.assertEqual(int(audios[0]['sample_rate']), 48000)
                else:
                    videos = [s for s in info['streams'] if s['codec_type'] == 'video']
                    self.assertEqual(len(videos), 1)
                    self.assertAlmostEqual(float(videos[0]['duration']), 1, delta=.002)
                cmd('ffmpeg', '-v', 'error', '-i', dest / filename, '-map', '0:a:0', '-f', 'null', '-')
            with (dest / 'markers.csv').open(newline='', encoding='utf-8') as file:
                rows = list(csv.reader(file))
            self.assertEqual(rows[0], ['cue', 'seconds', 'sample'])
            self.assertEqual([r[0] for r in rows[1:]], ["'=SUM(1,2)", "'  +formula", 'comma,"quote"', "'@call", "'-value"])
            self.assertEqual([int(r[2]) for r in rows[1:]], [4800, 9600, 14400, 19200, 24000])

    def test_protocol_whitelist_is_applied_to_local_inputs(self):
        with tempfile.TemporaryDirectory(prefix='sound-protocol-') as tmp:
            source = Path(tmp) / 'local.wav'
            with wave.open(str(source), 'wb') as out:
                out.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
                out.writeframes(struct.pack('<h', 2000) * 4800)
            original_run = subprocess.run
            with mock.patch.object(cues.subprocess, 'run', wraps=original_run) as called:
                cues.info(source)
                cues.ffmpeg('-i', source, '-f', 'null', '-')
            for call in called.call_args_list:
                args = list(map(str, call.args[0]))
                self.assertIn('-protocol_whitelist', args)
                self.assertEqual(args[args.index('-protocol_whitelist') + 1], 'file')
                if '-i' in args:
                    for i, arg in enumerate(args):
                        if arg == '-i':
                            self.assertEqual(args[i-2:i], ['-protocol_whitelist', 'file'])
            original_popen = subprocess.Popen
            with mock.patch.object(quality.subprocess, 'Popen', wraps=original_popen) as called:
                self.assertTrue(list(quality._levels(source)))
            args = called.call_args.args[0]
            i = args.index('-i')
            self.assertEqual(args[i-2:i], ['-protocol_whitelist', 'file'])
            self.assertEqual(Path(args[i+1]), source.resolve())

if __name__ == '__main__':
    unittest.main()
