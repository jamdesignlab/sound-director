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


def transcribe(source,destination):
    from basic_pitch.inference import predict
    if not source.is_file() or not source.stat().st_size:
        raise ValueError('Supply a local recording.')
    if destination.suffix.lower() not in ('.mid','.midi') or destination.exists() or destination.is_symlink():
        raise ValueError('Choose a new .mid file.')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        wav=Path(tmp)/'performance.wav'
        subprocess.run(['ffmpeg','-v','error','-n','-nostdin','-protocol_whitelist','file','-i',str(source.resolve()),
                        '-map','0:a:0','-ac','1','-ar','22050','-c:a','pcm_s16le',str(wav)],check=True)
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
    args=p.parse_args()
    try:
        print(json.dumps(transcribe(args.performance,args.output)))
    except (ImportError,OSError,RuntimeError,ValueError,subprocess.CalledProcessError) as exc:
        p.error(str(exc))
