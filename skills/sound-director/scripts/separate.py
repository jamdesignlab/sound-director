#!/usr/bin/env python3
"""Estimate existing performance layers locally. No synthesis or audio uploads."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import subprocess
import tempfile

REPO='https://huggingface.co/rostrumstudios/umxhq'
REVISION='6fbcfeab53e846b0fdbf4ae94ea5217453f785b9'
HASH='b26b5f5a4ff0e919825d28b355bac648908a271f00990bf8ca2f238c87863ec9'
NAMES=('vocals','drums','bass','other')
DEFAULT=Path.home()/'.cache/sound-director/umxhq.onnx'


def verify(path):
    with path.open('rb') as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
        if h.hexdigest()!=HASH:
            raise ValueError('Unexpected UMX-HQ weights.')


def setup(path):
    if not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as scratch:
            tmp=Path(scratch)/'umxhq.onnx'
            subprocess.run(['curl','--disable','--proto','=https','--proto-redir','=https',
                            '--max-redirs','5','--connect-timeout','20','--max-time','600',
                            '--max-filesize','536870912','--fail','--location','--silent','--show-error','--output',str(tmp),
                            REPO+'/resolve/'+REVISION+'/umxhq.onnx'],check=True)
            verify(tmp)
            path.hardlink_to(tmp)
    verify(path)


def load(path):
    import onnxruntime as ort
    verify(path)
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=3
    opts.inter_op_num_threads=1
    return ort.InferenceSession(str(path),opts,providers=['CPUExecutionProvider'])


def separate(samples,rate,model):
    """Time by stereo. Use mixture-phase, stereo-linked soft masks on a local window."""
    import numpy as np
    from scipy import signal
    length=len(samples)
    if not np.any(samples):
        return np.zeros((4,length,2),dtype=np.float32)
    pad=max(0,rate-length)
    x=np.pad(samples,((0,pad),(0,0)))
    if rate!=44100:
        x=signal.resample_poly(x,44100,rate,axis=0)
    window=4096
    opts=dict(nperseg=window,noverlap=window-1024,window='hann')
    _,_,mix=signal.stft(x.T,boundary='even',**opts)
    # scipy scales the Fourier bins by 1/sum(window). UMX consumes unscaled magnitudes.
    mag=np.ascontiguousarray(np.abs(mix)[None]*(window/2),dtype=np.float32)
    prediction=model.run(['stems'],{'mag':mag})[0][:,0]
    if not np.all(np.isfinite(prediction)):
        raise ValueError('Invalid model output.')
    energy=np.mean(prediction**2,axis=1,keepdims=True)
    masks=energy/np.maximum(energy.sum(axis=0,keepdims=True),1e-15)
    outputs=[]
    for mask in masks:
        _,y=signal.istft(mix*mask,**opts)
        y=y.T[:len(x)]
        if rate!=44100:
            y=signal.resample_poly(y,rate,44100,axis=0)
        outputs.append(y[:length])
    result=np.stack(outputs)
    # Keep any unassigned detail in the residual track, including energy above 22.05 kHz.
    result[-1]=samples-result[:-1].sum(axis=0)
    return result


def split(path,destination,weights):
    import numpy as np
    import soundfile as sf
    if not path.is_file() or not path.stat().st_size:
        raise ValueError('Supply a local recording.')
    if destination.exists() or destination.is_symlink():
        raise FileExistsError('Choose a new output directory.')
    destination.parent.mkdir(parents=True,exist_ok=True)
    model=load(weights)
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        folder=Path(folder)
        wav=folder/'source.wav'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-protocol_whitelist','file','-i',str(path.resolve()),'-map','0:a:0',
                        '-ac','2','-c:a','pcm_f32le','-rf64','auto',str(wav)],check=True)
        report={'backend':'Open-Unmix UMX-HQ, linked ratio masks, residual in other','revision':REVISION,
                'tracks':list(NAMES)}
        out=folder/'parts'
        out.mkdir()
        from contextlib import ExitStack
        with sf.SoundFile(wav) as src, ExitStack() as stack:
            rate=src.samplerate
            if not len(src) or not 8000<=rate<=192000:
                raise ValueError('Check source length and rate.')
            container='RF64' if len(src)*2*4+4096>=2**32 else 'WAV'
            report.update(rate=rate,frames=len(src),container=container)
            targets=[stack.enter_context(sf.SoundFile(out/(name+'.wav'),mode='x',samplerate=rate,
                     channels=2,format=container,subtype='FLOAT')) for name in NAMES]
            width,overlap=rate*16,rate
            ramp=np.linspace(0,1,overlap,dtype=np.float32)[None,:,None]
            start=0
            carry=None
            while start<len(src):
                src.seek(start)
                audio=src.read(width,dtype='float32',always_2d=True)
                if not np.isfinite(audio).all():
                    raise ValueError('Non-finite input.')
                stems=separate(audio,rate,model)
                if not np.isfinite(stems).all():
                    raise ValueError('Non-finite estimate.')
                if carry is not None:
                    stems[:,:overlap]=carry*(1-ramp)+stems[:,:overlap]*ramp
                if start+len(audio)==len(src):
                    end=len(audio)
                else:
                    end=len(audio)-overlap
                    carry=stems[:,end:].copy()
                for file,data in zip(targets,stems,strict=True):
                    file.write(data[:end])
                start+=end
        if not all(sf.info(out/(name+'.wav')).frames==report['frames'] for name in NAMES):
            raise ValueError('Track length mismatch.')
        (out/'separation.json').write_text(json.dumps(report,indent=2)+'\n')
        if destination.exists() or destination.is_symlink():raise FileExistsError('Output appeared during export.')
        out.rename(destination)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--weights',type=Path,default=DEFAULT)
    p.add_argument('--setup',action='store_true',help='Download and verify only the optional model, 142 MB.')
    p.add_argument('input',type=Path,nargs='?')
    p.add_argument('output',type=Path,nargs='?')
    args=p.parse_args()
    try:
        if args.setup:
            setup(args.weights)
            print('Verified',args.weights)
        elif args.input and args.output:
            print(json.dumps(split(args.input,args.output,args.weights),indent=2))
        else:
            p.error('Supply input and new output folder, or use --setup.')
    except (ImportError,OSError,ValueError,RuntimeError,subprocess.CalledProcessError) as exc:
        p.error(str(exc))
