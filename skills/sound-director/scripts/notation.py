#!/usr/bin/env python3
"""Make a local MIDI, editable MusicXML and printable score from a performance."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


def checked_xml(raw):
    from defusedxml import ElementTree as ET
    if len(raw) > 16_000_000:
        raise ValueError('Split large scores into smaller passages.')
    from xml.etree.ElementTree import ParseError
    try:
        root = ET.fromstring(raw)
    except ParseError as exc:
        raise ValueError('Malformed MusicXML.') from exc
    if root.tag != 'score-partwise' or not root.findall('./part/measure/note'):
        raise ValueError('Supply an uncompressed partwise MusicXML score with notes.')
    for node in root.iter():
        if node.tag.split('}')[-1] in {'image', 'link', 'opus'} or any(k.endswith('href') for k in node.attrib):
            raise ValueError('Remove external references before importing the score.')
    # Re-serialize in memory so no downstream reader follows a DTD.
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def print_svg(svg):
    # Some print engines ignore the anchor on nested header spans.
    from xml.etree import ElementTree as ET
    from defusedxml.ElementTree import fromstring
    root = fromstring(svg)
    ns = '{http://www.w3.org/2000/svg}'
    for group in root.iter(ns + 'g'):
        if 'pgHead' in group.get('class', ''):
            for text in group.findall(ns + 'text'):
                group.remove(text)
                for span in text.findall(ns + 'tspan'):
                    runs = [run for run in span.iter(ns + 'tspan') if (run.text or '').strip()]
                    if runs:
                        label = ET.SubElement(group, ns + 'text', dict(span.attrib))
                        label.set('font-size', runs[0].get('font-size', '450px'))
                        label.text = ''.join(run.text for run in runs)
        if group.get('class') == 'tempo':
            for text in group.findall(ns + 'text'):
                runs = [r for r in text.iter(ns + 'tspan') if (r.text or '').strip()]
                if len(runs) > 1 and runs[0].get('font-family') == 'Leipzig':
                    # Separate the music symbol and text to avoid a font fallback
                    # that replaces ordinary digits with missing-glyph boxes.
                    group.remove(text)
                    x = float(text.get('x', '0'))
                    for r in runs:
                        item = ET.SubElement(group, ns + 'text', dict(text.attrib))
                        item.set('x', str(x))
                        item.set('font-size', r.get('font-size', '405px'))
                        item.set('font-family', r.get('font-family', 'Tinos'))
                        item.text = r.text
                        x += float(item.get('font-size').removesuffix('px')) * len(r.text) * 0.54
    ET.register_namespace('', ns[1:-1])
    ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
    return ET.tostring(root, encoding='unicode')


def engrave(xml, pdf, playback=None):
    import verovio
    from fontTools.ttLib import TTFont
    from pypdf import PdfReader, PdfWriter
    from svg2pdf_py import FontDatabase, svg_to_pdf
    tk = verovio.toolkit()
    tk.setOptions({'inputFrom': 'musicxml', 'breaks': 'auto', 'pageWidth': 2100,
                   'pageHeight': 2970, 'scale': 40, 'footer': 'none', 'pageMarginTop': 125,
                   'pageMarginBottom': 125, 'pageMarginLeft': 100, 'pageMarginRight': 100})
    if not tk.loadData(xml.decode('utf-8')) or not 1 <= tk.getPageCount() <= 100:
        raise ValueError('Cannot lay out score. Check the notation or split the passage.')
    if playback is not None:
        import mido
        tk.renderToMIDIFile(str(playback))
        if not any(e.type == 'note_on' and e.velocity for t in mido.MidiFile(playback).tracks for e in t):
            raise ValueError('MusicXML produced no playable MIDI notes.')
    fonts = FontDatabase()
    with tempfile.TemporaryDirectory() as tmp:
        for name in ('Leipzig', 'Tinos-Regular', 'Tinos-Bold', 'Tinos-Italic'):
            font = TTFont(Path(tk.getResourcePath())/'fonts'/(name+'.woff2'))
            font.flavor = None
            path = Path(tmp)/(name+'.ttf')
            font.save(path)
            fonts.load_font_file(str(path))
        book = PdfWriter()
        for n in range(1, tk.getPageCount() + 1):
            svg = print_svg(tk.renderToSVG(n))
            page = PdfReader(BytesIO(svg_to_pdf(svg, fonts))).pages[0]
            book.add_page(page).scale_to(210*72/25.4, 297*72/25.4)
        book.write(str(pdf))
    return tk.getPageCount()


def export(source, destination, *, title=None, bpm=None, meter=None, grid=4, held=False):
    """Create a new bundle. Keep playback timing separate from staff spacing."""
    if destination.exists() or destination.is_symlink():
        raise FileExistsError('Choose a new output folder.')
    if not source.is_file() or not source.stat().st_size:
        raise ValueError('Supply a nonempty local performance.')
    ext = source.suffix.lower()
    kind = 'midi' if ext in ('.mid', '.midi') else 'musicxml' if ext in ('.musicxml', '.xml') else 'audio'
    if ext == '.mxl':
        raise ValueError('Export uncompressed .musicxml first.')
    if kind != 'audio' and (held or bpm is not None or meter):
        raise ValueError('Tempo, meter and held-note options are for recordings only.')
    if grid not in (3, 4, 8):
        raise ValueError('Unsupported notation grid.')
    if bpm is not None and not 4 <= bpm <= 600:
        raise ValueError('Check the tempo in quarter notes per minute.')
    if title and (len(title) > 120 or any(ord(c) < 32 for c in title)):
        raise ValueError('Choose a short, single-line title.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        work = Path(tmp)
        mid, xml, pdf = work/'performance.mid', work/'score.musicxml', work/'score.pdf'
        report = {'input': kind, 'estimated': kind == 'audio'}
        if kind == 'musicxml':
            if source.stat().st_size > 16_000_000:
                raise ValueError('Split large scores into smaller passages.')
            if title:
                raise ValueError('Edit the title in your MusicXML score before importing.')
            xml.write_bytes(checked_xml(source.read_bytes()))
        else:
            if kind == 'midi':
                shutil.copyfile(source, mid)
            else:
                from transcribe import transcribe
                transcribe(source, mid, held=held)
                report.update(method='held pitch' if held else 'Basic Pitch',
                              defaults_used=[k for k, v in [('tempo', bpm), ('meter', meter)] if not v])
            from staff import write_score
            report.update(write_score(mid, xml, grid, title or 'Performance', bpm, meter))
        report['pages'] = engrave(xml.read_bytes(), pdf, mid if kind == 'musicxml' else None)
        (work/'review.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        destination.mkdir()
        try:
            for f in work.iterdir():
                (destination/f.name).hardlink_to(f)
        except Exception:
            for f in work.iterdir():
                target = destination/f.name
                if target.is_file() and target.samefile(f):
                    target.unlink()
            destination.rmdir()
            raise
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input', type=Path)
    cli.add_argument('output', type=Path, help='New folder')
    cli.add_argument('--title')
    cli.add_argument('--bpm', type=float, help='Recording tempo in quarter notes per minute')
    cli.add_argument('--meter', help='Recording time signature, e.g. 6/8')
    cli.add_argument('--grid', choices=['straight', 'triplets', 'fine'], default='straight')
    cli.add_argument('--held-note', action='store_true', help='Recording of one sustained note only')
    args = cli.parse_args()
    grids = {'straight': 4, 'triplets': 3, 'fine': 8}
    try:
        print(json.dumps(export(args.input, args.output, title=args.title, bpm=args.bpm,
                                meter=args.meter, grid=grids[args.grid], held=args.held_note)))
    except (OSError, ImportError, ValueError, RuntimeError, EOFError, subprocess.CalledProcessError) as exc:
        cli.error(str(exc))


if __name__ == '__main__':
    main()
