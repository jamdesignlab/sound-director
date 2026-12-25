"""Optional, sample-timed gain, stereo balance and perspective on existing tracks."""
import math


def resolve(curve,marks,duration,limits):
    if not isinstance(curve,list) or not curve:
        raise ValueError('Use an ordered list of [time or mark, value] pairs.')
    times,values=[],[]
    for item in curve:
        if not isinstance(item,list) or len(item)!=2:
            raise ValueError('Each control point needs [time or mark, value].')
        at,value=item
        at=float(marks[at] if isinstance(at,str) else at)
        value=float(value)
        if not 0<=at<=duration or times and at<=times[-1]:
            raise ValueError('Ride points must increase within the cut.')
        low,high=limits
        if not low<=value<=high:
            raise ValueError(f'Choose a value between {low} and {high}.')
        times.append(at)
        values.append(value)
    return times,values


def process(path,out,spec,marks):
    try:
        import numpy as np
        import soundfile as sf
    except ImportError as e:
        raise ValueError('Mix rides require NumPy and SoundFile.') from e
    if not isinstance(spec,dict) or not spec or set(spec)-{'db','balance','filtered','lowpass_hz'}:
        raise ValueError('Use db, balance or filtered with lowpass_hz.')
    if ('lowpass_hz' in spec)!=('filtered' in spec):
        raise ValueError('For a low-pass blend, supply both lowpass_hz and filtered.')
    with sf.SoundFile(path) as source:
        if source.channels!=2:raise ValueError('Expected stereo timeline.')
        rate=source.samplerate
        duration=len(source)/rate
        limits={'db':(-120,60),'balance':(-1,1),'filtered':(0,1)}
        curves={k:resolve(spec[k],marks,duration,b) for k,b in limits.items() if k in spec}
        if 'filtered' in curves:
            try:
                from scipy.signal import butter,sosfilt
            except ImportError as e:
                raise ValueError('Filtering requires SciPy.') from e
            cutoff=float(spec['lowpass_hz'])
            if not math.isfinite(cutoff) or not 0<cutoff<rate/2:
                raise ValueError('Choose a cutoff below the Nyquist frequency.')
            sos=butter(2,cutoff,fs=rate,output='sos')
            state=np.zeros((len(sos),2,2))
        start=0
        with sf.SoundFile(out,mode='x',samplerate=rate,channels=2,subtype='FLOAT',
                          format='RF64' if len(source)*8>=2**32-4096 else 'WAV') as dest:
            for chunk in source.blocks(blocksize=65536,dtype='float64',always_2d=True):
                clock=(start+np.arange(len(chunk)))/rate
                start+=len(chunk)
                rides={k:np.interp(clock,*v)[:,None] for k,v in curves.items()}
                if 'filtered' in curves:
                    muted,state=sosfilt(sos,chunk,axis=0,zi=state)
                    chunk+=(muted-chunk)*rides['filtered']
                if 'db' in curves:
                    chunk*=10**(rides['db']/20)
                if 'balance' in curves:
                    # Attenuate only the far side. Preserve both channels at center.
                    p=rides['balance'][:,0]
                    chunk[:,0]*=np.cos(np.maximum(0,p)*np.pi/2)
                    chunk[:,1]*=np.cos(np.minimum(0,p)*np.pi/2)
                dest.write(chunk)
            if start!=len(source):
                raise ValueError('Incomplete audio read.')
    return {k:[[t,y] for t,y in zip(*points)] for k,points in curves.items()} | (
        {'lowpass_hz':cutoff} if 'filtered' in curves else {})
