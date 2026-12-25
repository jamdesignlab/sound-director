#!/usr/bin/env python3
"""Install only the reusable skill files. Keeps a backup when explicitly updating."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import os
import shutil
import tempfile

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'skills'/'sound-director'


def contents(folder):
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError(f'Expected a regular directory at {folder}')
    out={}
    for p in folder.rglob('*'):
        if p.name=='.DS_Store' or '__pycache__' in p.parts or p.suffix=='.pyc':
            continue
        if p.is_symlink():
            raise ValueError(f'Unexpected symbolic link at {p}')
        if p.is_file():
            out[p.relative_to(folder)]=p.read_bytes()
    return out


def default_location():
    user=Path.home()
    current=user/'.agents/skills'
    legacy=user/'.codex/skills'
    explicit=os.environ.get('CODEX_HOME')
    if explicit:
        return Path(explicit).expanduser()/'skills'
    if (legacy/SOURCE.name).exists() and not (current/SOURCE.name).exists():
        return legacy
    return current


def install(home,update=False):
    target=home/SOURCE.name
    home.mkdir(exist_ok=True,parents=True)
    expected=contents(SOURCE)
    if Path('SKILL.md') not in expected:
        raise ValueError('Missing skill entry point')
    if target.is_symlink() or (target.exists() and not target.is_dir()):
        raise ValueError(f'Cannot replace {target}')
    if target.exists() and contents(target)==expected:
        print('Already installed at',target)
        return
    if target.exists() and not update:
        raise ValueError(f'{target} has different files. Use --update to back them up and install this version.')
    backup=None
    with tempfile.TemporaryDirectory(prefix='.sound-director-',dir=home) as work:
        staged=Path(work)/'new'
        shutil.copytree(SOURCE,staged,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.DS_Store'))
        if contents(staged)!=expected:
            raise ValueError('Copy failed verification')
        if target.exists():
            stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            backup=home.parent/'skill-backups'/f'{SOURCE.name}-{stamp}'
            if backup.parent.is_symlink() or backup.is_symlink() or backup.exists():
                raise ValueError('Choose a safe, unused backup path')
            backup.parent.mkdir(exist_ok=True,parents=True)
            target.rename(backup)
        try:
            staged.rename(target)
        except Exception:
            if backup is not None:
                backup.rename(target)
            raise
    if backup is not None:
        print('Backup saved at',backup)
    print('Installed and verified',len(expected),'files at',target)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    default=default_location()
    parser.add_argument('--skills-dir',type=Path,default=default)
    parser.add_argument('--update',action='store_true')
    args=parser.parse_args()
    try:
        install(args.skills_dir.expanduser(),args.update)
    except (ValueError,OSError) as error:
        parser.error(str(error))
