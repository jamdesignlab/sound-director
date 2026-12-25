#!/usr/bin/env python3
"""Inspect a cut or render an editable cue sheet from existing files. Needs FFmpeg."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile


RATE=48000


def run(*args):
    # Protocol lists apply per input. A local playlist may itself reference URLs.
    if args[0]=='ffprobe':
        args=('ffprobe','-protocol_whitelist','file',*args[1:])
    elif args[0]=='ffmpeg':
        args=[v for arg in args for v in (('-protocol_whitelist','file',arg) if arg=='-i' else (arg,))]
    return subprocess.run([str(s) for s in args],capture_output=True,check=True,text=True)


def ffmpeg(*args):
    return run('ffmpeg','-nostdin','-v','error','-n',*args)


def info(file):
    return json.loads(run('ffprobe','-v','error','-show_streams','-show_format','-of','json',file).stdout)


def seconds(value):
    value=float(value)
    if not math.isfinite(value) or value<0:
        raise ValueError('Times must be finite, nonnegative seconds.')
    return value


def gain(value):
    v=float(value)
    if not math.isfinite(v) or abs(v)>120:
        raise ValueError('Use a finite level in dB. Omit a muted cue.')
    return v


def write(path,data):
    with path.open('x',encoding='utf8') as f:
        json.dump(data,f,indent=2,allow_nan=False,ensure_ascii=False)
        f.write('\n')


def probe(file):
    meta=info(file)
    picture=next((s for s in meta['streams'] if s['codec_type']=='video' and
                  not s.get('disposition',{}).get('attached_pic')),None)
    sound=next((s for s in meta['streams'] if s['codec_type']=='audio'),None)
    if not picture:
        raise ValueError('No video stream. For audio only, supply seconds in a cue sheet.')
    start=float(picture.get('start_time',0))
    if picture.get('duration'):
        duration=seconds(picture['duration'])
    else:
        # Container duration can include an audio tail after the last picture.
        data=run('ffprobe','-v','error','-select_streams',str(picture['index']),
                 '-show_frames','-show_entries','frame=best_effort_timestamp_time,duration_time,pkt_duration_time',
                 '-of','json',file)
        frames=json.loads(data.stdout)['frames']
        tail=frames and (frames[-1].get('duration_time') or frames[-1].get('pkt_duration_time'))
        if not tail or seconds(tail)==0:
            raise ValueError('Cannot determine last frame duration. Verify the picture timeline.')
        start=float(frames[0]['best_effort_timestamp_time'])
        duration=seconds(float(frames[-1]['best_effort_timestamp_time'])-start+float(tail))
    return dict(seconds=duration,fps=picture.get('avg_frame_rate'),frame_size=[picture['width'],picture['height']],
                picture_start=start,audio=bool(sound),
                audio_start=float(sound.get('start_time',0)) if sound else None,stream=picture['index'])


def scan(picture,out):
    import os
    p=probe(picture)
    # Retain relative times. These are visual changes for a person or vision model to review.
    vf="setpts=PTS-STARTPTS,scale=240:-2,select='gt(scene,0.27)',metadata=print:file=-"
    changes=ffmpeg('-i',picture,'-map',f"0:{p['stream']}",'-vf',vf,'-an','-f','null','-').stdout
    cuts=[round(float(t),6) for t in re.findall(r'pts_time:([\d.]+)',changes)]
    write(out,{'picture':os.path.relpath(picture,out.parent),'source':p,'changes':cuts,
               'marks':{},'tracks':[]})


def spot(picture,observations,assets,out):
    """Map reviewed frames to presentation times, even on variable-rate footage."""
    import os
    import statistics
    meta=probe(picture)
    info=run('ffprobe','-loglevel','error','-select_streams',str(meta['stream']),
             '-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',picture)
    frames=json.loads(info.stdout)['frames']
    times=[float(f['best_effort_timestamp_time']) for f in frames]
    if not times or any(a>b for a,b in zip(times,times[1:])):
        raise ValueError('Cannot resolve frame times. Verify the timeline first.')
    recordings={}
    for spec in assets:
        material,sep,path=spec.partition('=')
        if not sep or not re.fullmatch(r'[a-z][a-z0-9_-]{0,47}',material) or material in recordings:
            raise ValueError('Provide each material once, as role=local-file.')
        p=Path(path).expanduser().resolve()
        if not p.is_file():raise ValueError('Missing contact recording for '+material)
        recordings[material]=os.path.relpath(p,out.parent)
    passes=[json.loads(f.read_text()) for f in observations]
    seqs=[[e['material'] for e in rows] for rows in passes]
    if not seqs[0] or set(seqs[0])!=set(recordings) or any(seq!=seqs[0] for seq in seqs):
        raise ValueError('Resolve missing or conflicting contact identities before rendering.')
    marks={}
    by_material=defaultdict(list)
    notes=[]
    for i,role in enumerate(seqs[0]):
        indices=[rows[i]['frame'] for rows in passes]
        if not all(isinstance(n,int) and 0<=n<len(times) for n in indices):
            raise ValueError('Review the zero-based frame indices.')
        if max(indices)-min(indices)>1:
            raise ValueError(f'Review disagreement on event {i+1}.')
        frame=statistics.median_low(indices)
        stamp=times[frame]-times[0]
        name=role+'_'+str(len(by_material[role])+1)
        marks[name]=round(stamp,8)
        by_material[role].append(name)
        notes.append({'name':name,'frame':frame,'observed':indices})
    tracks=[{'role':key,'file':file,'placement':'contact','at':by_material[key]}
            for key,file in recordings.items()]
    write(out,{'picture':os.path.relpath(picture,out.parent),'source':meta,
               'observations':notes,'marks':marks,'tracks':tracks})


def contact_anchor(pcm,rate,channels,trace):
    """Keep an isolated contact intact. Advance only past a faint, separated tick."""
    import finish
    origin=round(trace['placed'][0]*rate)
    lead=round(trace['lead_seconds']*rate)
    # spot reports the whole selected clip length, including its lead. A fixed
    # lookahead can miss the attack, while the next copy could bias the level.
    stop=origin-lead+round(trace['tail_seconds']*rate)
    step=max(1,round(rate*.0015))
    energy=[finish.rms(pcm[i*channels:min(i+step,stop)*channels]) for i in range(origin,stop,step)]
    peak=max(energy,default=0)
    if not peak:
        return pcm
    gate=peak*.14
    first=next(i for i,v in enumerate(energy) if v>=gate)
    # Require a sustained dip relative to a preceding crest. A smooth rise
    # or one low window between cycles of a bass hit is not a separate tick.
    crest=energy[0]
    lull=0
    for i in range(1,first-1):
        if max(energy[i],energy[i+1])<crest/3:
            lull=i+2
        crest=max(crest,energy[i])
    # Protect an earlier impact even when the next one is louder. Through
    # the lull, a faint tick carries less energy than one window at the gate.
    if not lull or sum(v*v for v in energy[:lull])>=gate*gate:
        return pcm
    advance=first*step
    if advance>origin-lead:
        return pcm  # The first mark cannot accommodate the complete lead-in.
    count=advance*channels
    from array import array
    shifted=pcm[count:]
    shifted.extend(array('h',[0])*count)
    trace['precursor_seconds']=advance/rate
    trace['source_at']=(round(trace['source_at']*rate)+advance)/rate
    trace['lead_seconds']=(lead+advance)/rate
    return shifted


def layer_contact(x, rate, channels, at, duration, source_at=None, source_end=None):
    """Repeat one isolated effect, allowing its natural decay to cross another mark."""
    from array import array
    import finish
    positions = [finish.frames(t, rate) for t in at]
    n = finish.frames(duration, rate)
    if not positions or positions != sorted(set(positions)) or positions[-1] >= n:
        raise ValueError('Use distinct, increasing contact times inside the cut.')
    # Select from the whole isolated recording, independently of the gaps in the cut.
    length = len(x) // channels
    single, trace = finish.spot(x, rate, channels, [length/rate], 2*length/rate, source_at, source_end)
    if source_at is None:
        single = contact_anchor(single, rate, channels, trace)
    pre = round(trace['lead_seconds']*rate)
    total = round(trace['tail_seconds']*rate)
    start = length - pre
    clip = single[start*channels:(start+total)*channels]
    if not clip or start < 0 or not any(clip):
        raise ValueError('Check the source attack before layering.')
    base = array('d',[0.]) * (n*channels)
    cropped = []
    for at_sample in positions:
        offset = at_sample - pre
        left = max(0, -offset)
        right = min(total, n-offset)
        if left or right < total:
            cropped.append(at_sample/rate)
        # Only the film boundary can shorten a tail. Protect the last attack.
        fade = min(round(rate*.008), max(0, right-pre-1)) if right < total else 0
        for i in range(left, right):
            w = 1. if i < right-fade else .5-.5*math.cos(math.pi*(right-1-i)/fade)
            for c in range(channels):
                base[(offset+i)*channels+c] += w*clip[i*channels+c]
    peak = max(map(abs,base),default=0.)
    if not peak:
        raise ValueError('The selected gesture is inaudible at the requested marks.')
    gain = min(1.,32767/peak)
    y = array('h', (round(v*gain) for v in base))
    trace.update(placed=[i/rate for i in positions], boundary_trims=cropped,
                 overlap_gain_db=finish.db(gain))
    return y,trace


def safe_file(root,name):
    path=(root/str(name)).resolve()
    if not path.is_file():
        raise ValueError('Missing regular file '+str(name))
    return path


def plan(sheet,scratch):
    d=json.loads(sheet.read_text())
    allowed={'picture','source','changes','observations','seconds','marks','tracks','original_db','keep_original','rides'}
    if set(d)-allowed:
        raise ValueError('Unknown cue-sheet fields '+', '.join(sorted(set(d)-allowed)))
    p=d.get('picture')
    picture=safe_file(sheet.parent,p) if p else None
    metadata=probe(picture) if picture else None
    duration=metadata['seconds'] if picture else seconds(d['seconds'])
    frames=round(duration*RATE)
    if frames<1:raise ValueError('Empty timeline.')
    marks={k:seconds(v) for k,v in d.get('marks',{}).items()}
    if any(v>=duration for v in marks.values()):raise ValueError('Mark outside the current cut.')
    tracks=defaultdict(list)
    if picture and metadata['audio'] and d.get('keep_original',True):
        start=metadata['audio_start']-metadata['picture_start']
        tracks['production'].append((picture,start,0,None,gain(d.get('original_db',0)),True))
    contacts=[]
    for index,row in enumerate(d['tracks']):
        if set(row)-{'role','file','at','offset','duration','db','placement','continuous','source_end'}:
            raise ValueError('Unknown track option.')
        role=row['role']
        if not re.fullmatch(r'[a-z][a-z0-9_-]{0,47}',role) or role in ('production','mix'):
            raise ValueError('Use a simple lowercase role. production and mix are reserved.')
        source=safe_file(sheet.parent,row['file'])
        positions=row.get('at',0)
        offset=seconds(row.get('offset',0))
        if not isinstance(positions,list):
            positions=[positions]
        timestamps=[marks[t] if isinstance(t,str) else seconds(t) for t in positions]
        if not timestamps or max(timestamps)>=duration:
            raise ValueError(f'Cue for {role} is outside the video')
        mode=row.get('placement','start')
        if 'source_end' in row and (mode not in ('contact','overlap') or 'offset' not in row):
            raise ValueError('Use source_end with a confirmed offset in contact or overlap mode.')
        if mode in ('contact','overlap'):
            # Only for identical, isolated, nonmusical contacts. Choose from the full recording.
            import finish
            if 'duration' in row:
                raise ValueError('Leave room for natural contact tails. Omit duration for contact placement.')
            raw=scratch/f'input-{index}.wav'
            fx=scratch/f'placed-{index}.wav'
            ffmpeg('-i',source,'-map','0:a:0','-ac','2','-ar',str(RATE),'-c:a','pcm_s16le',raw)
            x,r,c=finish.read(raw)
            edit=layer_contact if mode=='overlap' else finish.spot
            stop=seconds(row['source_end']) if 'source_end' in row else None
            y,trace=edit(x,r,c,sorted(timestamps),duration,offset if 'offset' in row else None,stop)
            if mode=='contact' and 'offset' not in row:
                y=contact_anchor(y,r,c,trace)
            finish.write(fx,y,r,c)
            contacts.append({'index':index,'role':role,**trace})
            tracks[role].append((fx,0,0,duration,gain(row.get('db',0)),False))
            continue
        if mode!='start':
            raise ValueError('Use start, contact or overlap for placement.')
        for t in timestamps:
            length=seconds(row['duration']) if 'duration' in row else None
            if length is not None and offset>=length:raise ValueError('Invalid clip duration or offset')
            tracks[role].append((source,t-offset,offset,length,gain(row.get('db',0)),False))
    if not tracks:raise ValueError('Add at least one audible track.')
    return picture,metadata,frames,tracks,contacts


def combine(inputs,out,n):
    args=[]
    parts=[]
    for i,(path,start,anchor,duration,db,original) in enumerate(inputs):
        args.extend(['-i',path])
        shift=round(start*RATE)
        cut=max(0,-shift)
        stop=n-shift if duration is None else min(round(duration*RATE),n-shift)
        if not original:
            streams=info(path)['streams']
            stream=next((s for s in streams if s['codec_type']=='audio'),None)
            if not stream:raise ValueError('No audio in '+path.name)
            if 'duration' in stream and anchor>=float(stream['duration']):
                raise ValueError('Contact is outside '+path.name)
        if stop<=cut:raise ValueError('Empty cue '+path.name)
        parts.append(f'[{i}:a:0]aresample={RATE},aformat=sample_fmts=fltp:channel_layouts=stereo,'
                     f'atrim=start_sample={cut}:end_sample={stop},asetpts=N/SR/TB,volume={db}dB,'
                     f'adelay={max(0,shift)}S:all=1[a{i}]')
    stream=''.join(f'[a{i}]' for i in range(len(parts)))
    graph=';'.join(parts+[stream+f'amix=inputs={len(parts)}:normalize=0:duration=longest,'
                          f'apad=whole_len={n},atrim=end_sample={n}[sum]'])
    ffmpeg(*args,'-filter_complex',graph,'-map','[sum]','-c:a','pcm_f32le','-rf64','auto',out)


def true_peak(path):
    result=run('ffmpeg','-nostdin','-hide_banner','-nostats','-i',path,'-af',
               'aresample=192000,astats=metadata=0:reset=0:measure_perchannel=none:measure_overall=Peak_level',
               '-f','null','-')
    found=re.findall(r'Peak level dB:\s*([-+\d.inf]+)',result.stderr)
    if not found:raise ValueError('Unable to measure peak.')
    return float(found[-1])


def render(sheet,destination):
    if destination.exists():raise FileExistsError('Choose a fresh output folder.')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        root=Path(scratch)
        picture,metadata,n,tracks,contacts=plan(sheet,root)
        final=root/'export'
        final.mkdir()
        spec=json.loads(sheet.read_text())
        automation=spec.get('rides',{})
        if not isinstance(automation,dict) or set(automation)-set(tracks):
            raise ValueError('Each ride must name an existing role.')
        # Review source problems before mixing. A quiet take can be intentional.
        from quality import check_source
        warnings=[]
        for contact in contacts:
            if 'quiet_gap' in contact:
                row=spec['tracks'][contact['index']]
                start,end=contact['quiet_gap']
                warnings.append(dict(role=contact['role'],file=Path(row['file']).name,
                    warning=f'Listen for an extra contact after the quiet gap at {start:.3f} to {end:.3f} s in the source.'))
        checked=set()
        for row in spec['tracks']:
            path=safe_file(sheet.parent,row['file'])
            attack=row.get('placement') in ('contact','overlap')
            spans=row.get('continuous',[])
            if not isinstance(spans,list):
                raise ValueError('Use a list of [start, end] source intervals for continuous.')
            key=(row['role'],path,attack,json.dumps(spans))
            if key in checked:
                continue
            checked.add(key)
            for warning in check_source(path,attack=attack,continuous=spans):
                warnings.append({'role':row['role'],'file':path.name,'warning':warning})
        applied={}
        peaks={}
        for role,events in tracks.items():
            file=root/(role+'.wav')
            combine(events,file,n)
            if role in automation:
                from rides import process
                moved=root/('ride.'+role+'.wav')
                applied[role]=process(file,moved,automation[role],spec.get('marks',{}))
                moved.replace(file)
            peaks[role]=true_peak(file)
            if not math.isfinite(peaks[role]) and role!='production':
                raise ValueError('Silent role '+role)
        mix=root/'mix.wav'
        combine([(root/(r+'.wav'),0,0,n/RATE,0,False)for r in tracks],mix,n)
        peaks['mix']=true_peak(mix)
        if not math.isfinite(peaks['mix']):raise ValueError('Silent mix.')
        # A single linear gain keeps reimported stems in balance and permits null tests.
        trim=min(0.,-2-max(peaks.values()))
        for name in peaks:
            src=root/(name+'.wav')
            file=final/src.name
            ffmpeg('-i',src,'-map_metadata','-1','-map_chapters','-1','-map_metadata:s','-1',
                   '-af',f'volume={trim:.10f}dB','-c:a',
                   'pcm_s24le' if name=='mix' else 'pcm_f32le',file)
            stream=info(file)['streams'][0]
            if int(stream['duration_ts'])!=n or int(stream['sample_rate'])!=RATE:
                raise ValueError('Output length mismatch.')
        report={'contacts':contacts,'rate':RATE,'frames':n,'gain_db':trim,'tracks':list(tracks),
                'peak_db':{k:round(v+trim,4) if math.isfinite(v) else None for k,v in peaks.items()},
                'mix':{'file':'mix.wav','peak_db':true_peak(final/'mix.wav')}}
        if warnings:report['review']=warnings
        if applied:report['rides']=applied
        if picture:
            # Copy the picture. Do not pad or change its frame rate to suit the audio.
            mp4=root/'preview.mp4'
            try:
                ffmpeg('-copyts','-itsoffset',f"{-metadata['picture_start']:.9f}",'-i',picture,
                       '-i',final/'mix.wav','-map',f"0:{metadata['stream']}",'-map','1:a:0',
                       '-map_metadata','-1','-map_chapters','-1','-map_metadata:s','-1',
                       '-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',mp4)
            except subprocess.CalledProcessError as error:
                if 'codec not currently supported in container' not in error.stderr:
                    raise
                report['preview']={'skipped':'MP4 does not support the source video codec.'}
            else:
                p=probe(mp4)
                if (not p['audio'] or abs(metadata['seconds']-p['seconds'])>.002
                        or abs(p['audio_start']-p['picture_start'])>.002):
                    raise ValueError('Preview validation failed.')
                report['preview']={'duration':p['seconds'],'peak_db':true_peak(mp4)}
                mp4.rename(final/mp4.name)
        # Include timeline markers so the editor can move the cut without redrawing the timing.
        import csv
        marks=json.loads(sheet.read_text()).get('marks',{})
        with (final/'markers.csv').open('x',newline='',encoding='utf8') as target:
            markers=csv.writer(target)
            markers.writerow(['cue','seconds','sample'])
            for key,t in sorted(marks.items(),key=lambda item:float(item[1])):
                safe=("'" if key.lstrip().startswith(('=','+','-','@')) else '')+key
                markers.writerow([safe,seconds(t),round(seconds(t)*RATE)])
        write(final/'report.json',report)
        if destination.exists():raise FileExistsError('Output folder was created during render.')
        final.rename(destination)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('scan')
    a.add_argument('video',type=Path)
    a.add_argument('sheet',type=Path)
    s=sub.add_parser('spot',help='Convert visually confirmed frames to contact cues')
    s.add_argument('video',type=Path)
    s.add_argument('sheet',type=Path)
    s.add_argument('observations',type=Path,nargs='+',help='One or more ordered JSON lists of material and frame')
    s.add_argument('--sound',action='append',required=True,metavar='ROLE=FILE')
    b=sub.add_parser('render')
    b.add_argument('sheet',type=Path)
    b.add_argument('out',type=Path)
    args=p.parse_args()
    try:
        if args.cmd=='scan':
            scan(args.video.resolve(),args.sheet)
        elif args.cmd=='spot':
            spot(args.video.resolve(),args.observations,args.sound,args.sheet)
        else:
            print(json.dumps(render(args.sheet,args.out),indent=2))
    except (ValueError,KeyError,OSError,TypeError,OverflowError) as e:
        p.error(str(e))
    except subprocess.CalledProcessError as e:
        p.error(e.stderr[-800:])
