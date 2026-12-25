#!/usr/bin/env python3
"""Move several contacts in one effects take. Smooth varispeed changes pitch between marks."""
import argparse
import json
import math
from numbers import Real
from pathlib import Path


def anchors(intervals, rate, frames, seconds):
    """Each control pair is [observed time in recording, destination time in picture]."""
    if not isinstance(intervals,list) or not intervals:
        raise ValueError("Supply at least one interior pair of source and destination seconds.")
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("The cut duration must be positive.")
    points = [(0,0)]
    for pair in intervals:
        if not isinstance(pair,list) or len(pair) != 2 or not all(
                isinstance(t,Real) and not isinstance(t,bool) and math.isfinite(t) for t in pair):
            raise ValueError("Each pair needs two finite numbers.")
        points.append(tuple(round(float(t)*rate) for t in pair))
    points.append((frames,round(seconds*rate)))
    speeds = []
    for (a,t),(b,u) in zip(points,points[1:]):
        if not (a < b and t < u):
            raise ValueError("Both columns must increase strictly inside the take and cut.")
        # The derivative of smoothstep is largest halfway through each interval.
        middle = 1 + 1.5*((b-a)/(u-t) - 1)
        if not .5 <= middle <= 2:
            raise ValueError("Large speed change. Split the take or use a different event mark.")
        speeds.extend((1.,middle))
    return points, min(speeds), max(speeds)


def conform(source, output, pairs, seconds=None):
    """Use a shared sample clock for all channels. Never write to the input."""
    import numpy as np
    import soundfile as sf
    source, output = Path(source), Path(output)
    if output.suffix.lower() != '.wav':
        raise ValueError('Use a new .wav output path.')
    with sf.SoundFile(source) as f:
        rate, frames, channels = f.samplerate, len(f), f.channels
        if channels not in (1,2) or frames <= 0:
            raise ValueError('Use a nonempty mono or stereo recording.')
        duration = frames/rate if seconds is None else seconds
        points, low, high = anchors(pairs,rate,frames,duration)
        metadata = {'rate':rate,'frames':points[-1][1],'anchors_samples':points,
                    'speed_range':[round(low,5),round(high,5)]}
        shape = 'RF64' if points[-1][1]*4*channels >= 2**32-4096 else 'WAV'
        with sf.SoundFile(output,mode='x',format=shape,samplerate=rate,channels=channels,subtype='FLOAT') as dest:
            radius = 24
            taps = np.arange(1-radius,radius+1)
            for (a,t),(b,u) in zip(points,points[1:]):
                delta = b-a-(u-t)
                for start in range(t,u,8192):
                    count = min(8192,u-start)
                    if delta == 0:
                        f.seek(a+start-t)
                        buf = f.read(count,dtype='float64',always_2d=True)
                    else:
                        elapsed = np.arange(start,start+count)-t
                        z = elapsed/(u-t)
                        centers = a+elapsed+delta*z*z*(3-2*z)
                        speed = 1+(delta/(u-t))*6*z*(1-z)
                        # Windowed sinc interpolation. Lower the cutoff when speeding up.
                        ix = np.floor(centers).astype(np.int64)[:,None]+taps[None,:]
                        offset = ix-centers[:,None]
                        window = .42+.5*np.cos(np.pi*offset/radius)+.08*np.cos(2*np.pi*offset/radius)
                        weights = np.sinc(offset/np.maximum(1.,speed[:,None]))*window
                        weights /= weights.sum(axis=1)[:,None]
                        np.clip(ix,0,frames-1,out=ix)
                        left,right = int(ix[0,0]),int(ix[-1,-1])
                        f.seek(left)
                        section = f.read(right-left+1,dtype='float64',always_2d=True)
                        buf = np.einsum('ij,ijk->ik',weights,section[ix-left])
                    if len(buf)!=count or not np.isfinite(buf).all():
                        raise ValueError('Invalid samples in the recording.')
                    dest.write(buf)
            if dest.tell() != points[-1][1]:
                raise ValueError('Unexpected frame count.')
    return metadata


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('pairs',type=Path,help='JSON array of [recording second, picture second] pairs')
    parser.add_argument('output',type=Path)
    parser.add_argument('--seconds',type=float,help='New duration, default is the recorded length')
    args=parser.parse_args()
    try:
        print(json.dumps(conform(args.source,args.output,json.loads(args.pairs.read_text()),args.seconds),indent=2))
    except (ValueError,OSError,ImportError) as err:
        parser.error(str(err))
