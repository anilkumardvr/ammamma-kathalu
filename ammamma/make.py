"""Run from repository root. No publishing or Git operations."""
import json, os, re, subprocess as sp, sys
import chatgpt, providers
from pathlib import Path
import numpy as np
import yaml
from scipy.io import wavfile

A = Path('ammamma')
OUT = Path('out')
STORY = os.getenv('STORY', 'fireflies')
if not re.fullmatch(r'[a-z0-9_-]{1,40}',STORY) or not (A/'stories'/f'{STORY}.yaml').is_file():
    sys.exit('Unknown story')
WORK = Path('ak-work') / STORY
brand = yaml.safe_load((A/'brand.yaml').read_text())
story = yaml.safe_load((A/'stories'/f'{STORY}.yaml').read_text())
shots = story['shots']
if len(shots)!=10 or any(len(x)!=3 or x[2] not in ['flight','rain','mist','glow','swarm'] for x in shots):
    sys.exit('Expected ten narrated shots with supported effects')
WORK.mkdir(exist_ok=True, parents=True)
OUT.mkdir(exist_ok=True)

def run(*cmd):
    sp.run(list(map(str,cmd)),check=True)

def ff(*cmd):
    run('ffmpeg','-loglevel','error','-y',*cmd)

def art():
    for i,(_,scene,_) in enumerate(shots):
        prompt = ' '.join([scene+'.',brand['look'], 'Continuity reference, only include characters named in shot:',story['world']])
        print(f'Illustration {i+1}/10', flush=True)
        local = A/'art'/STORY/f'{i+1:02}.png'
        # Frame the individual film shots from the bundled production sheets.
        if STORY=='fireflies' and not local.exists():
            sheet=local.parent/('opening.png' if i<6 else 'ending.png')
            if sheet.is_file():
                x,y,w,h=[(4,4,370,674),(385,4,356,674),(753,4,392,674),
                         (4,690,370,670),(385,690,356,670),(753,690,392,670),
                         (5,5,458,824),(477,5,458,824),(5,843,458,824),(477,843,458,824)][i]
                ff('-i',sheet,'-vf',f'crop={w}:{h}:{x}:{y},scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920',
                   '-frames:v','1','-pix_fmt','rgb24','-f','rawvideo',WORK/f'{i}.rgb')
                continue
        if local.exists():
            data = local.read_bytes()
        elif os.getenv('AMMAMMA_ART')=='cloudflare':
            data = providers.draw(prompt,story['seed'])
        else:
            data = chatgpt.draw(i,scene,story,brand['look'],Path('ak-art')/STORY)
        if not data:
            sys.exit('Empty illustration')
        src = WORK/f'{i}.png'
        src.write_bytes(data)
        ff('-i',src,'-vf','scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920',
           '-frames:v','1','-pix_fmt','rgb24','-f','rawvideo',WORK/f'{i}.rgb')

def voice():
    sr=providers.SR
    parts=[shot[0] for shot in shots]
    clips=[]
    for i,line in enumerate(parts):
        print(f'Narration {i+1}/10',flush=True)
        clip=providers.narrate(line)
        if len(clip)<sr or not np.isfinite(clip).all() or np.std(clip)<.001:
            sys.exit(f'Invalid narration on line {i+1}')
        clips.append(clip)
    # Place silence between lines before making any small global tempo adjustment.
    speech=sum(map(len,clips))/sr
    gap=min(1.55,max(.22,(49-speech-.6)/10))
    seq=[np.zeros(int(.3*sr))]
    lines=[]
    for clip in clips:
        start=sum(map(len,seq))/sr
        lines.append(dict(start=start,end=start+len(clip)/sr))
        seq.extend([clip,np.zeros(int(gap*sr))])
    seq.append(np.zeros(int(.3*sr)))
    y=np.concatenate(seq)
    data=WORK/'data'
    data.mkdir(exist_ok=True)
    wavfile.write(data/'narration.wav',sr,(y/np.max(np.abs(y))*28000).astype(np.int16))
    (data/'lines.json').write_text(json.dumps(dict(duration=len(y)/sr,lines=lines)))

def score(cuts):
    sr=44100
    y=np.zeros(sr*50)
    chords=[[50,57,61,66,69],[47,54,57,62,66],[43,50,57,59,66],[45,52,59,61,64]]
    for i in range(25):
        chord=chords[i%4]
        for j,n in enumerate(chord+[chord[(i*3)%4+1]+12]):
            start=int(sr*(2*i+j*.084))
            t=np.arange(min(len(y)-start,4*sr))/sr
            p=2*np.pi*440*2**((n-69)/12)*t
            pluck=j==5
            env=(1-np.exp(-t*(130 if pluck else 5)))*np.exp(-t*(2 if pluck else 1))
            y[start:start+len(t)]+=.044*env*(np.sin(p)+.38*np.sin(p*(2.003 if pluck else 1.002)))
    y[-sr*2:]*=np.linspace(1,0,sr*2)
    return y

def ambience(cuts):
    """natural night sounds under the music: rain on rain shots, soft wind on mist shots, crickets elsewhere,
    crossfaded at the shot cuts. Synthesised here, so nothing is downloaded or licensed."""
    from scipy.signal import butter, sosfilt
    sr=44100; n=sr*50; rng=np.random.default_rng(story['seed'])
    white=rng.standard_normal(n)
    rain=sosfilt(butter(2,[400,7000],'band',fs=sr,output='sos'),white)
    rain+=0.6*sosfilt(butter(2,1800,'high',fs=sr,output='sos'),white*(rng.random(n)>.9985)*8)   # drops
    rain/=np.max(np.abs(rain))
    wind=sosfilt(butter(2,[120,700],'band',fs=sr,output='sos'),white)
    wind*=.6+.4*np.sin(2*np.pi*np.arange(n)/sr*.13)
    wind/=np.max(np.abs(wind))
    t=np.arange(n)/sr
    chirp=np.sin(2*np.pi*4700*t)*(np.sin(2*np.pi*28*t)>.2)*((t*1.7)%1<.18)          # cricket trills
    chirp+=.5*np.sin(2*np.pi*5300*t)*(np.sin(2*np.pi*31*t)>.3)*(((t+.47)*1.3)%1<.12)
    beds={'rain':(rain,.24),'mist':(wind,.12)}
    y=np.zeros(n); ramp=int(.4*sr)
    for i,(_,_,effect) in enumerate(shots):
        a,b=int(cuts[i]/30*sr),int(cuts[i+1]/30*sr)
        src,gain=beds.get(effect,(chirp,.035))
        a0,b0=max(0,a-ramp//2),min(n,b+ramp//2)
        env=np.ones(b0-a0); r=min(ramp,len(env)//2)
        env[:r]=np.linspace(0,1,r); env[-r:]=np.linspace(1,0,r)
        y[a0:b0]+=gain*src[a0:b0]*env
    y[-sr*2:]*=np.linspace(1,0,sr*2)
    return y

def stamp(frame):
    s,cs=divmod(round(frame*100/30),100)
    return f'0:00:{s:02}.{cs:02}'

def render(preview=False):
    # Snap edits to pauses between spoken lines. Reserve the last second for the resolve.
    if preview:
        speed=1
        cuts=list(range(0,1501,150))
    else:
        timing=json.loads((WORK/'data/lines.json').read_text())
        lines=timing['lines']
        speed=timing['duration']/49
        if not .73<=speed<=1.24 or len(lines)!=10:
            sys.exit('Voice outside safe tempo range. Adjust script length instead of truncating speech.')
        cuts=[0]+[round(30*(a['end']+b['start'])/(2*speed)) for a,b in zip(lines,lines[1:])]+[1500]
    if any(b-a<36 for a,b in zip(cuts,cuts[1:])):
        sys.exit('Shot too short')
    ass="""[Script Info]
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Noto Sans Telugu,68,&H00FFFFFF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,82,82,330,1
Style: Brand,Noto Sans Telugu,46,&H00A6E8FF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,8,50,50,135,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass+=f"Dialogue: 0,0:00:00.00,0:00:50.00,Brand,,0,0,0,,{brand['name']}\n"
    for i,(line,_,_) in enumerate(shots):
        ass+=f'Dialogue: 0,{stamp(cuts[i])},{stamp(cuts[i+1])},Caption,,0,0,0,,{{\\fad(120,100)}}{line}\n'
    (WORK/'titles.ass').write_text(ass)
    y=score(cuts)+ambience(cuts)
    wavfile.write(WORK/'bed.wav',44100,(32767*np.clip(y,-.99,.99)).astype(np.int16))
    run('g++','-O3','-fopenmp',A/'camera.cpp','-o',WORK/'camera')
    args=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30',
          '-i','-','-i',str(WORK/'bed.wav')]
    if not preview:
        args+=['-i',str(WORK/'data/narration.wav'),'-filter_complex',
               f'[2:a]atempo={speed},apad[v];[1:a][v]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=0[a]',
               '-map','0:v','-map','[a]']
    args+=['-vf',f"eq=contrast=1.05:saturation=1.08,colorbalance=rh=0.03:gh=0.015:bs=0.03,vignette=PI/5,ass={WORK}/titles.ass,fade=in:d=0.35,fade=out:st=49.4:d=0.6",
           '-c:v','libx264','-preset','veryfast','-threads','3','-crf','17','-pix_fmt','yuv420p',
           '-c:a','aac','-movflags','+faststart','-t','50',str(OUT/'short.mp4')]
    FS=1080*1920*3; X=12              # 0.4 s crossfade into each next shot, total stays exactly 1500 frames
    with sp.Popen(args,stdin=sp.PIPE) as enc:
        tail=[]
        for i,(_,_,effect) in enumerate(shots):
            n=cuts[i+1]-cuts[i]+(X if i<len(shots)-1 else 0)
            with (WORK/f'{i}.rgb').open('rb') as src:
                cam=sp.Popen([str(WORK/'camera'),str(n),str(i),effect,str(story['seed'])],stdin=src,stdout=sp.PIPE)
                new=[]
                for k in range(n):
                    fr=cam.stdout.read(FS)
                    if len(fr)!=FS: sys.exit(f'camera stopped on shot {i+1}')
                    if k<len(tail):
                        w=(k+1)/(X+1); w=w*w*(3-2*w)
                        fr=(np.frombuffer(tail[k],np.uint8)*(1-w)+np.frombuffer(fr,np.uint8)*w).astype(np.uint8).tobytes()
                    if k>=n-X and i<len(shots)-1: new.append(fr)      # held back, blended into the next shot
                    else: enc.stdin.write(fr)
                if cam.wait(): sys.exit(f'camera failed on shot {i+1}')
            tail=new
        enc.stdin.close()
    if enc.returncode:
        sys.exit('Encoder failed')
    meta=dict(channel=brand['name'],title=story['title'],duration=50,story=STORY,
              narrated=not preview,frames=cuts,script=[s[0] for s in shots])
    meta["english"]=story["english"]
    (OUT/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
    verify()

def verify():
    mp4=OUT/'short.mp4'
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',mp4]))['streams']
    video=next(s for s in streams if s['codec_type']=='video')
    audio=next(s for s in streams if s['codec_type']=='audio')
    if (video['width'],video['height'],int(video['nb_frames']),video['r_frame_rate'])!=(1080,1920,1500,'30/1'):
        sys.exit('Invalid video dimensions or frames')
    if any(abs(float(s['duration'])-50)>.024 for s in (video,audio)):
        sys.exit('Invalid duration')
    if not json.loads((OUT/'meta.json').read_text())['title']:
        sys.exit('No title')
    pcm=sp.check_output(['ffmpeg','-v','error','-i',mp4,'-vn','-ar','8000','-f','s16le','-'])
    if not pcm or np.std(np.frombuffer(pcm,dtype='<i2'))<185:
        sys.exit('Audio too quiet')
    print('Verified 1080x1920, 1500 frames, 50 seconds, audio and metadata')

if __name__=='__main__':
    {'art':art,'voice':voice,'render':render,'preview':lambda:render(True),'verify':verify}[sys.argv[1]]()
