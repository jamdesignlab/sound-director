#!/usr/bin/env python3
"""Find missed, extra and repeated attacks in a dry effects track. Never changes audio."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import find_peaks
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import min_weight_full_bipartite_matching


def attacks(samples, rate, gap=.150):
    """Return spectral-flux attack times without seeing the requested times."""
    hop = round(.005 * rate)
    length = 4 * hop
    padded = np.pad(samples, ((length//2,length//2),(0,0)))
    frames = np.lib.stride_tricks.sliding_window_view(padded, length, axis=0)[::hop]
    window = np.hanning(length)
    old = np.zeros((1,samples.shape[1],length//2+1))
    flux = []
    for start in range(0,len(frames),256):
        spectrum = np.abs(np.fft.rfft(frames[start:start+256]*window,axis=-1))
        rise = np.maximum(0.,np.diff(spectrum,axis=0,prepend=old))
        flux.extend(np.linalg.norm(rise,axis=(1,2)).tolist())
        old = spectrum[-1:].copy()
    if not max(flux,default=0):
        return []
    curve = np.asarray(flux)/max(flux)
    peaks, _ = find_peaks(np.r_[0.,curve,0.],prominence=.085)
    edges = []
    last = -len(curve)
    for peak in peaks-1:
        if peak-last < round(gap*rate/hop):
            continue
        last = peak
        start = max(0,peak-round(.050*rate/hop))
        gate = max(.085,.20*curve[peak])
        edge = start+int(np.argmax(curve[start:peak+1]>=gate))
        edges.append(float(min(edge*hop,len(samples)-1)/rate))
    return edges


def match(expected, detected, window):
    """Maximum one-to-one count, then minimum summed distance. Strict window."""
    n, m = len(expected), len(detected)
    if not n or not m:
        return []
    # One dummy column per reference keeps the matrix sparse. A single missed
    # match costs more than all admissible timing errors combined.
    rows, cols, costs = list(range(n)), list(range(m,m+n)), [n+2.]*n
    found = np.asarray(detected)
    for i,t in enumerate(expected):
        left,right = np.searchsorted(found,[t-window,t+window])
        for j in range(left,right):
            distance = abs(t-detected[j])
            if distance < window and not math.isclose(distance,window,abs_tol=1e-12,rel_tol=0):
                rows.append(i)
                cols.append(j)
                costs.append(1.+distance/window)
    graph = csr_matrix((costs,(rows,cols)),shape=(n,n+m))
    a,b = min_weight_full_bipartite_matching(graph)
    return [(int(i),int(j)) for i,j in zip(a,b) if j<m]


def inspect(expected, detected, duration, window=.05, gap=.150):
    if not (math.isfinite(duration) and duration>0 and 1e-12<window<math.inf and 0<gap<math.inf):
        raise ValueError('Use a positive duration, detection gap and tolerance.')
    for data in (expected,detected):
        if any(type(t) not in (float,int) or not 0<=t<duration for t in data):
            raise ValueError('Times must be numbers in seconds inside the track.')
    refs,found = sorted(expected),sorted(detected)
    if len(set(refs))!=len(refs):
        raise ValueError('Use one distinct time per expected contact on this track.')
    pairs = match(refs,found,window)
    used,chosen = {i for i,_ in pairs},{j for _,j in pairs}
    misses = [t for i,t in enumerate(refs) if i not in used]
    extras = [t for j,t in enumerate(found) if j not in chosen]
    n = len(pairs)
    review = []
    if any(b-a<gap for a,b in zip(refs,refs[1:])):
        review.append('Close contacts may merge in this detector. Inspect the waveform and listen at half speed.')
    if any(min(t,duration-t)<window for t in misses):
        review.append('Inspect the start or end of the export before moving a boundary cue.')
    # Extra peaks recurring after different cues may be embedded in the same source.
    after = []
    for t in extras:
        i = int(np.searchsorted(refs,t))-1
        if i in used:
            after.append((t-refs[i],i))
    after.sort()
    repeated = []
    j = 0
    for i,(offset,_) in enumerate(after):
        while j<len(after) and after[j][0]-offset<=.010:
            j+=1
        if j-i>len(repeated) and len({idx for _,idx in after[i:j]})>1:
            repeated = after[i:j]
    if len({i for _,i in repeated})>1:
        lag = round(1000*float(np.median([d for d,_ in repeated])))
        count = len({i for _,i in repeated})
        review.append(f'Unmatched peaks about {lag} ms after {count} cues. Solo the tail and listen for a second hit or natural texture.')
    return dict(expected=len(refs),detected=len(found),matched=n,extra=len(extras),missed=len(misses),
                precision=n/len(found) if found else None, recall=n/len(refs) if refs else None,
                f1=2*n/(len(found)+len(refs)) if found or refs else None,window_ms=1000*window,
                minimum_peak_gap_ms=gap*1000,extra_s=extras,missed_s=misses,
                matches=[dict(target_s=refs[i],attack_s=found[j],error_ms=round(1000*(found[j]-refs[i]),3))
                         for i,j in pairs],review=review)


def marks(data, role):
    if isinstance(data,list) and not role:
        return data
    if not isinstance(data,dict) or not role or not isinstance(data.get('contacts'),list):
        raise ValueError('Supply a JSON list of seconds, or render report.json and --role.')
    groups = [row['placed'] for row in data['contacts'] if row['role']==role]
    if not groups:
        raise ValueError('No contact times for that role.')
    return [t for group in groups for t in group]


def check(path, refs, window=.05, gap=.150):
    samples, rate = sf.read(path,always_2d=True)
    if rate<8000 or len(samples)<32 or not np.isfinite(samples).all():
        raise ValueError('Expected a nonempty finite audio track at 8 kHz or higher.')
    return inspect(refs,attacks(samples,rate,gap),len(samples)/rate,window,gap)


def from_file(path, times, role=None, window=.05, gap=.150):
    data = json.loads(times.read_text())
    refs = marks(data,role)
    if role:
        info = sf.info(path)
        if (role in ('mix','production') or path.name!=role+'.wav' or
                role not in data.get('tracks',[]) or info.frames!=data.get('frames') or
                info.samplerate!=data.get('rate')):
            raise ValueError('Choose the matching dry role WAV from this render, or supply a list of seconds.')
        if any(type(t) not in (float,int) for t in refs):
            raise ValueError('Invalid placement in render report.')
        unique = sorted(set(refs))
        result = check(path,unique,window,gap)
        if len(unique)!=len(refs):
            result['coincident_placements'] = len(refs)-len(unique)
            result['review'].append('Coincident layers count as one expected attack on a single track.')
        return result
    return check(path,refs,window,gap)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('audio',type=Path)
    p.add_argument('times',type=Path,help='JSON seconds array or the render report')
    p.add_argument('--role',help='Contact role from report.json')
    p.add_argument('--window-ms',type=float,default=50)
    p.add_argument('--rapid',action='store_true',help='Check closely spaced peaks, including possible rebounds')
    args = p.parse_args()
    try:
        result = from_file(args.audio,args.times,args.role,args.window_ms/1000,.035 if args.rapid else .150)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,KeyError,TypeError,RuntimeError,OSError) as error:
        p.error(str(error))
