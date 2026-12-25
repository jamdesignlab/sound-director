#!/usr/bin/env python3
"""Build verified offline distributions. Does not publish, install or contact a service."""
import argparse
import hashlib
from pathlib import Path
import re
import zipfile
from install import ROOT, SOURCE, contents


def payload():
    data=contents(SOURCE)
    # Distribute just skill text and scripts. Fail closed if anything new appears.
    for path,content in data.items():
        text=content.decode('utf-8')
        if not (path==Path('SKILL.md') or path==Path('agents/openai.yaml') or
                (path.parent==Path('references') and path.suffix=='.md') or
                (path.parent==Path('scripts') and path.suffix in {'.py','.txt'})):
            raise ValueError('Review before packing '+str(path))
        if any(term in text for term in ('/Users/','/home/','X-Amz-Signature','?sig=','PRIVATE KEY')):
            raise ValueError('Possible private path or secret in '+str(path))
        if path.suffix=='.md':
            for link in re.findall(r'\]\(([^)]+)\)',text):
                if link.startswith(('https://','#')):
                    continue
                target=(SOURCE/path.parent/link.split('#')[0]).resolve()
                if not target.is_relative_to(SOURCE) or target.relative_to(SOURCE) not in data:
                    raise ValueError('Missing link '+link)
    if not data[Path('SKILL.md')].startswith(b'---\nname: sound-director\n'):
        raise ValueError('Check entry point')
    return {'sound-director/'+file.as_posix():body for file,body in data.items()}


def package(path,data):
    with zipfile.ZipFile(path,'x') as archive:
        for name,body in sorted(data.items()):
            entry=zipfile.ZipInfo(name)
            entry.create_system=3
            entry.external_attr=0o100644<<16
            archive.writestr(entry,body,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(path) as archive:
        if len(archive.namelist())!=len(data) or any(archive.read(n)!=v for n,v in data.items()):
            raise ValueError('Archive changed')
    print(hashlib.sha256(path.read_bytes()).hexdigest(),path.name,sep="  ")


def build(output):
    data=payload()
    output.mkdir(parents=True,exist_ok=True)
    license_text=(ROOT/'LICENSE').read_bytes()
    package(output/'sound-director.zip',dict(data,**{'sound-director/LICENSE':license_text}))
    files={'skills/'+key:v for key,v in data.items()}
    for name in ['install.py','LICENSE','INSTALL.md','package_skill.py']:
        files[name]=(ROOT/name).read_bytes()
    package(output/'sound-director-codex.zip',{'sound-director/'+k:v for k,v in files.items()})


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    build(cli.parse_args().output)
