import importlib.util
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]

def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / (name + '.py'))
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

install = module('install')

class InstallationTests(unittest.TestCase):
    def test_install_idempotence_and_update_backup(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'source'
            source.mkdir()
            (source / 'SKILL.md').write_text('first')
            home = root / 'skills'
            with mock.patch.object(install, 'SOURCE', source):
                install.install(home)
                target = home / 'source'
                self.assertEqual((target / 'SKILL.md').read_text(), 'first')
                install.install(home)
                (source / 'SKILL.md').write_text('second')
                with self.assertRaises(ValueError):
                    install.install(home)
                self.assertEqual((target / 'SKILL.md').read_text(), 'first')
                install.install(home, update=True)
                self.assertEqual((target / 'SKILL.md').read_text(), 'second')
                backups = list((root / 'skill-backups').glob('source-*'))
                self.assertEqual(len(backups), 1)
                self.assertEqual((backups[0] / 'SKILL.md').read_text(), 'first')

    def test_rejects_symlinked_target_and_source_entry(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'source'
            source.mkdir()
            (source / 'SKILL.md').write_text('first')
            home = root / 'skills'
            home.mkdir()
            (home / 'source').symlink_to(source, target_is_directory=True)
            with mock.patch.object(install, 'SOURCE', source), self.assertRaises(ValueError):
                install.install(home, update=True)
            (source / 'alias').symlink_to(source / 'SKILL.md')
            with self.assertRaises(ValueError):
                install.contents(source)

    def test_package_contents_match_reviewed_payload(self):
        import sys
        sys.path.insert(0, str(ROOT))
        try:
            import package_skill
            payload = package_skill.payload()
            self.assertIn('sound-director/SKILL.md', payload)
            with tempfile.TemporaryDirectory() as temp:
                output = Path(temp)
                package_skill.build(output)
                with zipfile.ZipFile(output / 'sound-director.zip') as archive:
                    self.assertEqual(set(archive.namelist()), set(payload) | {'sound-director/LICENSE'})
                    for name, data in payload.items():
                        self.assertEqual(archive.read(name), data)
                with zipfile.ZipFile(output / 'sound-director-codex.zip') as archive:
                    self.assertIn('sound-director/install.py', archive.namelist())
                    self.assertEqual(archive.read('sound-director/skills/sound-director/SKILL.md'), payload['sound-director/SKILL.md'])
        finally:
            sys.path.remove(str(ROOT))

if __name__ == '__main__':
    unittest.main()
