#!/usr/bin/env python3
"""Transcribe an authorized existing instrumental performance. No composition or playback."""
from pathlib import Path
import argparse
import json
import tempfile
import subprocess


def load_model():
    import basic_pitch
    from basic_pitch.inference import Model
    path=basic_pitch.build_icassp_2022_model_path(basic_pitch.FilenameSuffix.onnx)
    return Model(path)


def held_note(wav):
    """For one sustained pitch only. Pool stable, audible frames across vibrato."""
    import librosa
    import numpy as np
    import pretty_midi
    y, sr = librosa.load(wav, sr=None)
    if len(y) < sr // 8 or np.max(np.abs(y)) < 1e-5:
        raise ValueError('No reliable held pitch.')
    hop, window = 256, 4096
    rms = librosa.feature.rms(y=y, frame_length=window, hop_length=hop)[0]
    active = np.flatnonzero(rms > 0.15 * rms.max())
    hz = librosa.yin(y, sr=sr, fmin=27.5, fmax=4186, frame_length=window, hop_length=hop)
    pitches = librosa.hz_to_midi(hz[active])
    center = float(np.median(pitches))
    if not np.isfinite(center) or np.mean(np.abs(pitches - center) < 0.8) < 0.65:
        raise ValueError('Unstable pitch. Try ordinary transcription.')
    start = max(0, active[0] * hop / sr)
    end = min(len(y) / sr, (active[-1] + 1) * hop / sr)
    part = pretty_midi.Instrument(program=0)
    part.notes.append(pretty_midi.Note(velocity=90, pitch=round(center), start=start, end=end))
    midi = pretty_midi.PrettyMIDI()
    midi.instruments.append(part)
    return midi, part.notes


def transcribe(source, destination, *, held=False):
    if not source.is_file() or not source.stat().st_size:
        raise ValueError('Supply a local recording.')
    if destination.suffix.lower() not in ('.mid','.midi') or destination.exists() or destination.is_symlink():
        raise ValueError('Choose a new .mid file.')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        wav=Path(tmp)/'performance.wav'
        subprocess.run(['ffmpeg','-v','error','-n','-nostdin','-protocol_whitelist','file','-i',str(source.resolve()),
                        '-map','0:a:0','-ac','1','-ar','22050','-c:a','pcm_s16le',str(wav)],check=True)
        if held:
            transcription, notes = held_note(wav)
        else:
            from basic_pitch.inference import predict
            _,transcription,notes=predict(wav,model_or_model_path=load_model(),melodia_trick=False)
        if not notes:
            raise ValueError('No reliable note events. Nothing written.')
        scratch=Path(tmp)/'estimate.mid'
        with scratch.open('xb') as output:
            transcription.write(output)
        if not scratch.is_file() or not scratch.stat().st_size:
            raise ValueError('Empty transcription.')
        destination.hardlink_to(scratch)
    return {'events':len(notes),'estimated':True,'quantized':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('performance',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--held-note', action='store_true', help='Only for a recording of one sustained pitch.')
    args=p.parse_args()
    try:
        print(json.dumps(transcribe(args.performance,args.output,held=args.held_note)))
    except (ImportError,OSError,RuntimeError,ValueError,subprocess.CalledProcessError) as exc:
        p.error(str(exc))
