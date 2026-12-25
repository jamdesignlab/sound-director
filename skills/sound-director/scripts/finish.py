#!/usr/bin/env python3
"""Inspect or edit a copy of a mono or stereo PCM16 WAV. All times are seconds."""
from array import array
import argparse
import json
import math
from pathlib import Path
import statistics
import sys
import wave


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rms(samples):
    return math.sqrt(sum(x*x for x in samples) / max(1, len(samples)))


def db(value):
    return round(20*math.log10(value), 3) if value > 0 else None


def frames(x, rate):
    require(math.isfinite(x) and x >= 0, 'Expected a finite, nonnegative time.')
    return round(x*rate)


def read(path):
    with wave.open(str(path), 'rb') as f:
        channels, width, rate, count = f.getparams()[:4]
        require(channels in (1,2) and width == 2, 'Convert a copy to mono or stereo PCM16 WAV first.')
        raw = array('h', f.readframes(count))
        require(len(raw) == count*channels and count > 0, 'Empty or truncated WAV.')
        if sys.byteorder != 'little':
            raw.byteswap()
    return raw, rate, channels


def write(path, x, rate, channels):
    require(path.suffix.lower() == '.wav', 'Use a new .wav path.')
    require(max(map(abs, x), default=0) > 0, 'Edit produced silence.')
    out = x
    if sys.byteorder != 'little':
        out = array('h', x)
        out.byteswap()
    with path.open('xb') as file:
        with wave.open(file, 'wb') as w:
            w.setparams((channels,2,rate,0,'NONE','not compressed'))
            w.writeframes(out.tobytes())


def regions(x, rate, c):
    # Coherent multi-channel energy. Distinguish separate impulses from a ringing tail.
    hop=max(1, round(rate*.003))
    power=[rms(x[i:i+c*hop]) for i in range(0,len(x),c*hop)]
    high=max(power)
    if not high:
        return []
    floor=min(statistics.median(power), high*.1)
    trigger=max(high*.065, floor*3)
    gap=max(1, round(rate*.09/hop))
    active=[i for i,v in enumerate(power) if v>=trigger]
    groups=[]
    for i in active:
        if not groups or i-groups[-1][1] > gap:
            groups.append([i,i])
        else:
            groups[-1][1]=i
    result=[]
    for k,(first,last) in enumerate(groups):
        level=max(power[first:last+1])
        a=first
        while a and power[a-1]>max(floor*1.6,level*.012):
            a-=1
        stop=groups[k+1][0] if k+1<len(groups) else len(power)
        b=last+1
        while b < stop and max(power[b:min(stop,b+gap)])>max(floor*2,level*.007):
            b+=1
        result.append((a*hop,min(len(x)//c,(b+1)*hop),level))
    return result


def distinct_impacts(x, rate, c, regions_found):
    """Split a train only after two sharp renewals across sustained quiet valleys.

    Keep a paired latch or a swaying resonant tail intact. A single quiet
    sample or a dip between low-frequency cycles is insufficient evidence.
    """
    hop=max(1,round(rate*.002))
    for a,b,level in regions_found:
        energy=[rms(x[i*c:min(i+hop,b)*c]) for i in range(a,b,hop)]
        peak=max(energy)
        if not peak:
            continue
        attacks=[]
        low=None
        valley=None
        for i,value in enumerate(energy):
            if value<=peak*.04:
                if low is None:
                    low=i
                if i-low>=3:
                    valley=(low,i)
            else:
                low=None
            if value>=peak*.28:
                if not attacks:
                    attacks.append((i,0))
                elif valley and i-valley[1]<=6:
                    # Split inside the trough. No copy includes the next attack.
                    left,right=valley
                    attacks.append((i,(left+right)//2))
                valley=None
        if len(attacks)<3:
            yield a,b,level
            continue
        starts=[cut for _,cut in attacks]
        for start,end in zip(starts,starts[1:]+[len(energy)]):
            yield a+start*hop,min(b,a+end*hop),max(energy[start:end])


def late_return(clip, rate, channels):
    """Look for a second sound after a quiet tail. An advisory never changes samples."""
    hop=max(1,round(rate*.001))
    size=hop*channels
    levels=[rms(clip[i:i+size]) for i in range(0,len(clip),size)]
    peak=max(levels,default=0)
    if not peak:
        return None
    high=levels.index(peak)
    floor=peak*10**(-32/20)
    last=high
    for i in range(high+1,len(levels)):
        if levels[i]<floor:
            continue
        if (i-last-1)*hop>=.090*rate:
            return (last+1)*hop, i*hop
        last=i
    return None


def spot(x, rate, c, at, duration, source_at=None, source_end=None):
    n=frames(duration,rate)
    spots=[frames(t,rate) for t in at]
    require(spots and spots==sorted(set(spots)) and spots[-1]<n, 'Use increasing marks inside the output.')
    if source_end is not None:
        require(source_at is not None,'Confirm the source attack before setting its end.')
        end=frames(source_end,rate)
        require(frames(source_at,rate)<end<=len(x)//c,'Use an end after the attack and inside the source.')
    else:
        hits=regions(x,rate,c)
        require(hits,'No audible hit.')
    if source_at is None:
        # Prefer a clear attack with weight behind it. A single loud tick is a poor proxy.
        choices=[]
        candidates=list(distinct_impacts(x,rate,c,hits))
        for start,end,level in candidates:
            onset=next(i//c for i in range(start*c,end*c) if abs(x[i])>=level*.18)
            lead=min(onset-start,spots[0])
            available=min(b-a for a,b in zip(spots,spots[1:]+[n+lead]))
            if end-onset+lead>available:
                continue
            body=x[onset*c:min(end,onset+round(.12*rate))*c]
            mass=math.sqrt(sum(v*v for v in body)/max(1,round(.12*rate)*c))
            prior=rms(x[max(0,start-round(.08*rate))*c:start*c])
            weight=(level*max(mass,1)**2)**(1/3)/(1+prior/max(1,mass))
            choices.append((weight,start,end,onset))
        require(choices,'No isolated hit fits. Adjust the spacing or edit the tail first.')
        _,start,end,contact=max(choices,key=lambda row:row[0])
    else:
        start=frames(source_at,rate)
        require(start<len(x)//c,'Source mark is outside the recording.')
        if source_end is None:
            _,end,_=min(hits,key=lambda row:abs(row[0]-start))
        contact=start
    pre=min(contact-start,spots[0])
    start=contact-pre
    length=end-start
    require(length>0,'Select a mark at the start of an audible hit.')
    room=min(b-a for a,b in zip(spots,spots[1:]+[n+pre]))
    require(length<=room,'Tail would be cut or overlap. Select an isolated hit or edit the tail first.')
    y=array('h',[0])*(n*c)
    clip=x[start*c:end*c]
    require(any(clip),'The source interval is silent.')
    fade=min(round(rate*.008),length//5)
    for j in range(fade):
        w=.5-.5*math.cos(math.pi*j/fade)
        for ch in range(c):
            q=(length-1-j)*c+ch
            clip[q]=round(clip[q]*w)
    for mark in spots:
        y[(mark-pre)*c:(mark-pre+length)*c]=clip
    report={'source_at':contact/rate,'lead_seconds':pre/rate,'tail_seconds':length/rate,
            'placed':[t/rate for t in spots]}
    if source_end is not None:
        report['source_end']=end/rate
    else:
        gap=late_return(clip,rate,c)
        if gap:
            report['quiet_gap']=[(start+g)/rate for g in gap]
    if source_at is None and len(candidates)>len(hits):
        report['separated_attacks']=len(candidates)-len(hits)
    return y,report


def bed(x,rate,c,under,depth_db=None,keep_present=False,settle=False):
    n=len(x)//c
    windows=sorted([frames(a,rate),frames(b,rate)] for a,b in under)
    merged=[]
    for a,b in windows:
        require(0<=a<b<=n,'Speech must fit inside the bed.')
        if merged and merged[-1][1]>=a:
            merged[-1][1]=max(b,merged[-1][1])
        else:
            merged.append([a,b])
    require(depth_db is None or math.isfinite(depth_db) and depth_db>=0,'Attenuation must be a finite positive dB value or zero.')
    y=x[:]
    env=array('f',[1])*n
    touched=bytearray(n)
    report=[]
    for k,(a,b) in enumerate(merged):
        left=merged[k-1][1] if k else 0
        right=merged[k+1][0] if k+1<len(merged) else n
        flanks=[rms(x[l*c:r*c]) for l,r in ((left,a),(b,right)) if r-l>=min(rate//8,(b-a)//2)]
        body=rms(x[a*c:b*c])
        active=[f for f in flanks if f>0]
        before=db(min(active)/body) if active and body else None
        # Work from both neighboring phrases. Never lift a requested mute or an empty passage.
        depth=depth_db if depth_db is not None else max(0, min(18,10-(before or 0)))
        if keep_present and depth_db is None and before is not None and active:
            # A note crossing the boundary can hide an almost inaudible accompaniment.
            edge=min(round(.22*rate),(b-a)//4)
            interior=rms(x[(a+edge)*c:(b-edge)*c])
            sustained=math.sqrt(body*interior) if interior else body
            quietest=db(max(active)/sustained)
            # Ease an excessive drop only when there is a real signal. Protect the quieter flank.
            room=20*math.log10(30000/max(1,max(map(abs,x[a*c:b*c]))))
            lift=min(24,quietest-17,before-8,room,2*(db(body/32768)+72))
            if lift>0:
                depth=-lift
        gain=10**(-depth/20)
        lead=min(round(.15*rate),(b-a)//3,a if gain<=1 else n)
        release=min(round(.25*rate),(b-a)//2,n-b if gain<=1 else n)
        start,end=(a-lead,b+release) if gain<=1 else (a,b)
        for i in range(start,end):
            if gain>1:
                f=max(0,1-(i-start)/max(1,lead),1-(end-1-i)/max(1,release))
            else:
                f=(a-i)/lead if i<a else (i-b)/release if i>=b else 0
            target=gain+(1-gain)*(.5-.5*math.cos(math.pi*f))
            env[i]=min(env[i],target) if touched[i] else target
            touched[i]=1
        report.append({'under':[a/rate,b/rate],'before_db':before,'attenuation_db':round(depth,3)})
    for i,gain in enumerate(env):
        if gain!=1:
            for ch in range(c):
                q=i*c+ch
                y[q]=round(x[q]*gain)
                require(-32768<=y[q]<=32767,"Insufficient headroom for this gain.")
    tail=0
    if settle:
        # Only for finite cues. Taper an active edge, preserve an existing quiet decay.
        available=n-merged[-1][1]
        if available>1:
            release_level=rms(y[-min(available,round(.04*rate))*c:])
            phrase=rms(y[-available*c:])
            ratio=release_level/max(1,phrase)
            if ratio>0:
                tail=min(available//3,round(rate*(.018+.4*min(1,ratio))))
                for i in range(tail):
                    w=.5-.5*math.cos(math.pi*i/max(1,tail-1))
                    for ch in range(c):
                        j=(n-1-i)*c+ch
                        y[j]=round(w*y[j])
    return y,{'windows':report,'tail_seconds':tail/rate}


def dialogue(music,rate,c,voice,vc,score_only=False):
    """Follow dry, pre-aligned narration. Keep each spoken phrase on one smooth ride."""
    n=len(music)//c
    require(n and n*vc==len(voice),'Align the dry voice and score on the same timeline first.')
    hop=max(1,round(rate*.08))
    boundaries=list(range(0,n,hop))+[n]
    speech=[rms(voice[a*vc:b*vc]) for a,b in zip(boundaries,boundaries[1:])]
    peak=max(speech)
    # Group active speech through short pauses. Avoid gating the score word by word.
    groups=[]
    for j,v in enumerate(speech):
        if v<max(1,peak*.08):
            continue
        if not groups or (j-groups[-1][-1]-1)*hop>rate*.65:
            groups.append([])
        groups[-1].append(j)
    y=music[:]
    rides=[]
    for group in groups:
        a,b=boundaries[group[0]],boundaries[group[-1]+1]
        ratios=[]
        for j in group:
            left,right=boundaries[j:j+2]
            ratios.append(rms(music[left*c:right*c])/speech[j])
        # At a busy moment, apportion power by the two actual signal levels.
        # A quiet score needs almost no change. A loud one yields more space.
        ratio=sorted(ratios)[round((len(ratios)-1)*.7)]
        gain=1/math.hypot(1,ratio)
        attack=min(a,round(rate*.24),(b-a)//2)
        release=min(n-b,round(rate*.4),b-a)
        for i in range(a-attack,b+release):
            phase=(a-i)/attack if i<a else (i-b)/release if i>=b else 0
            mult=gain+(1-gain)*(.5-.5*math.cos(math.pi*phase))
            for ch in range(c):
                k=i*c+ch
                y[k]=round(music[k]*mult)
        rides.append({'under':[a/rate,b/rate],'attenuation_db':db(1/gain)})
    report={'windows':rides,'output_gain_db':0.,'score_only':score_only}
    if score_only:
        return y,c,report
    channels=max(c,vc)
    def summed():
        for i in range(n):
            for ch in range(channels):
                yield y[i*c+ch%c]+voice[i*vc+ch%vc]
    # One gain for the entire mix, only if samples would overload.
    scale=min(1,32767/max(1,max(map(abs,summed()))))
    report['output_gain_db']=db(scale)
    return array('h',(round(v*scale) for v in summed())),channels,report


def steady_ambience(x,rate,c):
    """Only for stationary wraps. Reduce audible recurrent surges without a seam."""
    n=len(x)//c
    count=max(1,round(n/(rate*.01)))
    limits=[round(i*n/count) for i in range(count+1)]
    energy=[rms(x[a*c:b*c]) for a,b in zip(limits,limits[1:])]
    typical=statistics.median(energy)
    if typical<1:
        return {'note':'Near-silence, unchanged'}
    dbs=[20*math.log10(max(level,.01)/typical) for level in energy]
    # Smooth broad swells and catch isolated droplets. Wrap both envelopes.
    def rolling(seq,r,op):
        return [op(seq[j%count] for j in range(i-r,i+r+1)) for i in range(count)]
    slow=rolling(dbs,15,statistics.median)
    floor=statistics.median(slow)
    pop=[max(0,u-v-5) for u,v in zip(dbs,slow)]
    # Detect bright taps above a quieter bed, including ones that straddle the join.
    diff=[rms([x[i]-x[i-c] for i in range(a*c,b*c)]) for a,b in zip(limits,limits[1:])]
    # A breeze or a repeating chirp can be obvious without being any louder overall.
    ref=max(1,statistics.median(diff))
    bright=[20*math.log10(max(1,v)/ref) for v in diff]
    local=rolling(bright,24,statistics.median)
    high=rolling(bright,9,statistics.median)
    gust=rolling([max(0,(u-floor)*.8,(v-1)*.68) for u,v in zip(slow,high)],6,statistics.mean)
    for i,(v,bg) in enumerate(zip(bright,local)):
        pop[i]=max(pop[i],(v-bg-4)*.85)
    peaks=rolling(pop,1,max)
    trim=[min(13,g+p*.92) for g,p in zip(gust,peaks)]
    trim=rolling(trim,1,statistics.mean)
    for i,(a,b) in enumerate(zip(limits,limits[1:])):
        for j in range(a,b):
            t=(j-a)/(b-a)-.5
            other=(i+(1 if t>=0 else -1))%count
            gain=10**(-(trim[i]+abs(t)*(trim[other]-trim[i]))/20)
            for ch in range(c):
                k=j*c+ch
                x[k]=round(x[k]*gain)
    return {'maximum_trim_db':round(max(trim),2)}


def stationary(x,rate,c):
    """Reduce recurring outliers only in an explicitly stationary ambience."""
    try:
        import numpy as np
        from scipy import ndimage, signal
    except ImportError as exc:
        raise ValueError('Install NumPy and SciPy for --texture or use --steady alone.') from exc
    audio=np.asarray(x,dtype=float).reshape(-1,c)
    n=len(audio)
    require(n>=rate//2,'Texture treatment requires at least half a second.')
    # Wrap the analysis so neither side of the join is treated as a new sound.
    # Use the same real gain on both channels of each time-frequency bin.
    pad=round(.16*rate)
    y=np.pad(audio,((pad,pad),(0,0)),mode='wrap')
    size=8*max(8,round(rate*.042/8))
    options={'nperseg':size,'noverlap':size-size//8,'window':'hann'}
    _,_,z=signal.stft(y.T,fs=rate,**options)
    energy=np.mean(np.abs(z)**2,axis=0)
    power=ndimage.gaussian_filter(energy,(1.7,1.3))
    floor=np.median(power,axis=1,keepdims=True)
    rise=10*np.log10((power+1e-8)/(floor+1e-8))
    # The typical downward fluctuation estimates variation without counting sudden ticks.
    spread=-np.percentile(rise,20,axis=1,keepdims=True)
    excess=np.maximum(0,rise-np.clip(2.35*spread,3,7))
    mask=ndimage.gaussian_filter(ndimage.maximum_filter(excess,(3,3)),(1.6,1.25))
    attenuation=np.minimum(30,mask*1.17)
    _,clean=signal.istft(z*10**(-attenuation/20),fs=rate,**options)
    y=clean.T[pad:pad+n]
    # Suppress only the bright part of a remaining tick. Retain the low bed underneath.
    cutoff=min(900,.15*rate)
    hp=signal.butter(2,cutoff,btype='highpass',fs=rate,output='sos')
    high=signal.sosfiltfilt(hp,np.pad(y,((pad,pad),(0,0)),mode='wrap'),axis=0)[pad:-pad]
    energy=np.mean(high**2,axis=1)
    cut=np.zeros(n)
    def smooth(v,width):
        return ndimage.uniform_filter1d(v,max(1,round(rate*width)),mode='wrap')
    for window in (.001,.009):
        envelope=10*np.log10(np.maximum(1e-6,smooth(energy,window)))
        low,median=np.percentile(envelope,[20,50])
        threshold=median+max(2,3*(median-low))
        peaks=ndimage.maximum_filter1d(envelope,max(1,round(rate*window)),mode='wrap')
        cut=np.maximum(cut,smooth(np.clip(peaks-threshold,0,18),window))
    y-=high*(1-10**(-cut[:,None]/20))
    rms_db=10*np.log10(np.maximum(.01,smooth(np.mean(y*y,axis=1),.12)))
    trim=smooth(np.clip(.78*(rms_db-np.median(rms_db)),-2,6),.075)
    y*=10**(-trim[:,None]/20)
    gain=min(1,32767/max(1,float(np.abs(y).max())))
    x[:]=array('h',np.rint(y*gain).astype('int16').ravel().tobytes())
    return {'spectral_db':round(float(attenuation.max()),2),'tick_db':round(float(cut.max()),2),
            'texture_scale_db':db(gain)}


def loop(x, rate, c, duration, steady=False, texture=False):
    n=frames(duration,rate)
    extra=len(x)//c-n
    require(n>1 and extra>1,'Need a continuous take longer than the target loop, with an overlap handle.')
    # The join to the next cycle is contiguous in the original recording.
    h=min(extra,n//2)
    require(h>1,'Insufficient overlap.')
    offset=(extra-h)//2
    base=x[offset*c:(offset+n)*c]
    tail=x[(offset+n)*c:(offset+n+h)*c]
    # Compensate correlated material so a sustained room tone does not surge.
    num=sum(a*b for a,b in zip(base,tail))
    den=math.sqrt(sum(a*a for a in base[:h*c])*sum(b*b for b in tail))
    corr=max(0,min(1,num/den)) if den else 0
    blend=array('d')
    for i in range(h):
        phase=(math.pi/2)*i/(h-1)
        a,b=math.cos(phase),math.sin(phase)
        k=math.sqrt(1+2*corr*a*b)
        for ch in range(c):
            q=i*c+ch
            blend.append((a*tail[q]+b*base[q])/k)
    peak=max(map(abs,blend),default=0)
    scale=min(1,32767/max(1,peak))
    if scale<1:
        base=array('h',(round(s*scale) for s in base))
    base[:h*c]=array('h',(round(s*scale) for s in blend))
    meta={'overlap':h/rate,'correlation':round(corr,4),'gain_db':db(scale)}
    if texture:
        meta.update(stationary(base,rate,c))
    elif steady:
        meta.update(steady_ambience(base,rate,c))
    return base,meta


def main():
    p=argparse.ArgumentParser(description=__doc__)
    commands=p.add_subparsers(dest='action',required=True)
    for name,helptext in [('inspect','Read levels and likely attacks'),('spot','Place an isolated nonmusical effect at contacts'),('bed','Duck an instrumental under speech'),('dialogue','Mix a score and an aligned dry voice'),('loop','Join continuous ambience with spare audio')]:
        cmd=commands.add_parser(name,help=helptext)
        cmd.add_argument('input',type=Path)
        if name=='dialogue':
            cmd.add_argument('voice',type=Path,help='Aligned dry voice, same duration and sample rate as the score')
            cmd.add_argument('--score-only',action='store_true',help='Write only the adjusted score')
        if name!='inspect':
            cmd.add_argument('output',type=Path)
        if name in ('spot','loop'):
            cmd.add_argument('--duration',type=float,required=True)
        if name=='loop':
            cmd.add_argument('--texture',action='store_true',help='Reduce recurring bright noises in stationary ambience with NumPy and SciPy.')
            cmd.add_argument('--steady',action='store_true',help='Gently reduce recurrent surges in stationary ambience only.')
        if name=='spot':
            cmd.add_argument('--at',nargs='+',type=float,required=True)
            cmd.add_argument('--source-at',type=float,help='Confirmed attack in the original recording, in seconds')
            cmd.add_argument('--source-end',type=float,help='Exclusive end in the same recording, with --source-at')
        if name=='bed':
            cmd.add_argument('--under',nargs=2,type=float,action='append',required=True,metavar=('START','END'))
            cmd.add_argument('--depth-db',type=float)
            cmd.add_argument('--settle',action='store_true',help='Taper an active ending on a finite score.')
            cmd.add_argument('--keep-present',action='store_true',help='Ease an excessive dip only for verified continuous music.')
    a=p.parse_args()
    try:
        x,rate,c=read(a.input)
        if a.action=='inspect':
            y,meta=x,{'attacks':[round(l/rate,4) for l,_,_ in regions(x,rate,c)]}
        elif a.action=='spot':
            y,meta=spot(x,rate,c,a.at,a.duration,a.source_at,a.source_end)
        elif a.action=='dialogue':
            voice,vr,vc=read(a.voice)
            require(vr==rate,'Convert both tracks to the same sample rate first.')
            y,c,meta=dialogue(x,rate,c,voice,vc,a.score_only)
        elif a.action=='bed':
            y,meta=bed(x,rate,c,a.under,a.depth_db,a.keep_present,a.settle)
        else:
            y,meta=loop(x,rate,c,a.duration,a.steady,a.texture)
        if a.action!='inspect':
            write(a.output,y,rate,c)
        meta.update(seconds=len(y)/rate/c,sample_rate=rate,channels=c,peak_dbfs=db(max(map(abs,y))/32768))
        print(json.dumps(meta,allow_nan=False))
    except (ValueError,OverflowError,OSError,EOFError,wave.Error) as err:
        p.error(str(err))


if __name__=='__main__':
    main()
