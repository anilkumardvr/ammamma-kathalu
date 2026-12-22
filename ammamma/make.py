"""Run from repository root. No publishing or Git operations."""
import json, os, subprocess as sp, sys
import chatgpt, providers
from pathlib import Path
import numpy as np
import yaml
from scipy.io import wavfile

A = Path('ammamma')
OUT = Path('out')
WORK = Path('ak-work') / os.getenv('STORY','fireflies')
STORY = os.getenv('STORY', 'fireflies')
if not STORY.replace('-','').replace('_','').isalnum():
    sys.exit('Unknown story')
brand = yaml.safe_load((A/'brand.yaml').read_text())
SFILE = next((f for f in (A/f'{STORY}.yaml', A/'stories'/f'{STORY}.yaml') if f.is_file()), None)
if not SFILE:
    sys.exit(f'No story file for {STORY} (ammamma/{STORY}.yaml or ammamma/stories/{STORY}.yaml)')
story = yaml.safe_load(SFILE.read_text(encoding='utf-8'))
# the spoken goodbye: "follow for more stories", one of brand.yaml's cta lines, picked per story so it varies
CTAS = brand.get('cta') or ['మరిన్ని కథల కోసం అమ్మమ్మ కథలు ఫాలో అవ్వండి!']
CTA = story.get('cta') or CTAS[sum(map(ord, STORY)) % len(CTAS)]
shots = story['shots']
HOOK = 'మీకు తెలుసా?'          # every video opens with this question, spoken and on screen
# optional sound effects: {shot number: what is heard}, at most four
sounds = story.get('sounds') or {}
if not isinstance(sounds,dict) or len(sounds)>4 or any(k not in range(1,11) or not isinstance(v,str) or not 5<=len(v)<=200 for k,v in sounds.items()):
    sys.exit('sounds must map up to four shot numbers (1-10) to a short English description')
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
        local = next((A/'art'/STORY/f'{i+1:02}{e}' for e in ('.png','.jpg','.jpeg','.webp') if (A/'art'/STORY/f'{i+1:02}{e}').exists()),
                     A/'art'/STORY/f'{i+1:02}.png')
        if os.getenv('ART_SOURCE')=='chatgpt' and not local.exists():
            sys.exit(f'Picture {i+1:02} for {STORY} is not in ammamma/art/{STORY}/ yet (ChatGPT uploads them).')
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
        data = local.read_bytes() if local.exists() else chatgpt.draw(i,scene,story,brand['look'],Path('ak-art')/STORY) if os.getenv('ART_SOURCE')=='codex' else providers.draw(prompt,story['seed'],short=f"{scene}. {story['world'][:300]}")
        if not data:
            sys.exit('Empty illustration')
        src = WORK/f'{i}{local.suffix if local.exists() else ".png"}'
        src.write_bytes(data)
        ff('-i',src,'-vf','scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920',
           '-frames:v','1','-pix_fmt','rgb24','-f','rawvideo',WORK/f'{i}.rgb')

def voice():
    sr=providers.SR
    parts=[shot[0] for shot in shots]+[CTA]
    clips=[]
    spoken=[]
    for i,line in enumerate(parts):
        print(f'Narration {i+1}/{len(parts)}',flush=True)
        clip,times=providers.narrate(line)
        spoken.append(times)
        if len(clip)<sr or not np.isfinite(clip).all() or np.std(clip)<.001:
            sys.exit(f'Invalid narration on line {i+1}')
        clips.append(clip)
    # Place silence between lines before making any small global tempo adjustment.
    speech=sum(map(len,clips))/sr
    gap=min(1.55,max(.22,(49-speech-.6)/len(parts)))
    seq=[np.zeros(int(.3*sr))]
    lines=[]
    for clip,times in zip(clips,spoken):
        start=sum(map(len,seq))/sr
        lines.append(dict(start=start,end=start+len(clip)/sr,words=times and [[start+a,start+b] for a,b in times]))
        seq.extend([clip,np.zeros(int(gap*sr))])
    seq.append(np.zeros(int(.3*sr)))
    y=np.concatenate(seq)
    data=WORK/'data'
    data.mkdir(exist_ok=True)
    wavfile.write(data/'narration.wav',sr,(y/np.max(np.abs(y))*28000).astype(np.int16))
    (data/'lines.json').write_text(json.dumps(dict(duration=len(y)/sr,lines=lines)))
    for old in data.glob('*.npy'): old.unlink()
    theme=providers.music(brand['music'])
    if theme is not None: np.save(data/'theme.npy',theme)
    print('Music: composed theme' if theme is not None else 'Music: built-in score')
    for k,what in sounds.items():
        x=providers.sound(what)
        if x is not None: np.save(data/f'sound{k}.npy',x)

def level(x,rms):
    return x*min(rms/max(1e-6,float(np.sqrt(np.mean(x**2)))),.9/max(1e-6,float(np.max(np.abs(x)))))

def theme():
    """the channel's composed theme, or None to use the built-in score"""
    f=WORK/'data/theme.npy'
    if not f.exists(): return None
    sr=44100; x=np.load(f)[:sr*50].astype(np.float64); y=np.zeros(sr*50); y[:len(x)]=level(x,.075)
    end=len(x); y[max(0,end-3*sr):end]*=np.linspace(1,0,end-max(0,end-3*sr))
    return y

def effects(cuts):
    sr=44100; y=np.zeros(sr*50)
    for k in sounds:
        f=WORK/f'data/sound{k}.npy'
        if not f.exists(): continue
        a=int((cuts[k-1]/30+.15)*sr); x=level(np.load(f).astype(np.float64),.07)[:max(0,min(int((cuts[k]-cuts[k-1])/30*sr),len(y)-a))]
        r=min(sr//3,len(x)//2)
        if r: x[:r//4]*=np.linspace(0,1,r//4); x[-r:]*=np.linspace(1,0,r)
        y[a:a+len(x)]+=x
    return y

def caption(line,words,start,end,style):
    """one caption; the word being spoken is lit in gold when its timing is known"""
    head='Dialogue: 0,{},{},'+style+',,0,0,0,,'
    if not words:
        return head.format(stamp(start),stamp(end))+'{\\fad(120,100)}'+line+'\n'
    text=line.split(); out=''
    at=[start]+[min(end,max(start,w[0]*30)) for w in words[1:]]+[end]
    for i,(a,b) in enumerate(zip(at,at[1:])):
        if round(b*100/30)<=round(a*100/30): continue
        fade=('{\\fad(120,0)}' if i==0 else '')+('{\\fad(0,100)}' if i==len(text)-1 else '')
        lit=' '.join('{\\1c&H0047D7FF&}'+w+'{\\1c&H00FFFFFF&}' if j==i else w for j,w in enumerate(text))
        out+=head.format(stamp(a),stamp(b))+fade+lit+'\n'
    return out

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
        speed=1; lines=[]
        cuts=list(range(0,1501,150))
        cta_at=1425
    else:
        timing=json.loads((WORK/'data/lines.json').read_text())
        lines=timing['lines']
        speed=timing['duration']/49
        if not .73<=speed<=1.24 or len(lines) not in (10,11):
            sys.exit('Voice outside safe tempo range. Adjust script length instead of truncating speech.')
        bounds=[round(30*(a['end']+b['start'])/(2*speed)) for a,b in zip(lines,lines[1:])]
        cuts=[0]+bounds[:9]+[1500]
        cta_at=bounds[9] if len(lines)==11 else None
    if any(b-a<36 for a,b in zip(cuts,cuts[1:])):
        sys.exit('Shot too short')
    ass="""[Script Info]
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Noto Sans Telugu,68,&H00FFFFFF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,82,82,330,1
Style: Hook,Noto Sans Telugu,74,&H0047D7FF,&H00FFFFFF,&H002A1052,&H002A1052,-1,0,0,0,100,100,0,0,3,20,0,8,60,60,250,1
Style: Follow,Noto Sans Telugu,64,&H0047D7FF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,5,90,90,0,1
Style: Brand,Noto Sans Telugu,46,&H00A6E8FF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,8,50,50,135,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass+=f"Dialogue: 0,0:00:00.00,0:00:50.00,Brand,,0,0,0,,{brand['name']}\n"
    if shots[0][0].startswith(HOOK): ass+=f"Dialogue: 1,{stamp(0)},{stamp(cuts[1])},Hook,,0,0,0,,{{\\fad(0,200)}}{HOOK}\n"
    for i,(line,_,_) in enumerate(shots):
        end=cta_at if (i==len(shots)-1 and cta_at) else cuts[i+1]
        words=lines[i].get('words') if lines else None
        ass+=caption(line,words and [[a/speed,b/speed] for a,b in words],cuts[i],end,'Caption')
    if cta_at:
        ass+=f'Dialogue: 0,{stamp(cta_at)},{stamp(1500)},Follow,,0,0,0,,{{\\fad(150,0)}}{CTA}\n'
    (WORK/'titles.ass').write_text(ass)
    composed=None if preview else theme()
    y=(score(cuts) if composed is None else composed)+ambience(cuts)*(1 if composed is None else .6)
    if not preview: y+=effects(cuts)
    wavfile.write(WORK/'bed.wav',44100,(32767*np.clip(y,-.99,.99)).astype(np.int16))
    run('g++','-O3','-fopenmp',A/'camera.cpp','-o',WORK/'camera')
    args=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30',
          '-i','-','-i',str(WORK/'bed.wav')]
    if not preview:
        args+=['-i',str(WORK/'data/narration.wav'),'-filter_complex',
               f'[2:a]atempo={speed},apad,asplit[v][k];'
               '[1:a][k]sidechaincompress=threshold=0.04:ratio=5:attack=30:release=450[bed];'      # music dips under the voice
               '[bed][v]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]',
               '-map','0:v','-map','[a]']
    args+=['-vf',f"eq=contrast=1.05:saturation=1.08,colorbalance=rh=0.03:gh=0.015:bs=0.03,vignette=PI/5,ass={WORK}/titles.ass,fade=out:st=49.4:d=0.6",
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
    meta["cta"]=CTA
    for k in ('source','kind','moral'):
        if story.get(k): meta[k]=story[k]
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

def check():
    """quick validation of a story file before any paid call: shape, effects, length of the Telugu lines"""
    te=[x[0] for x in shots]
    total=sum(map(len,te))+len(CTA)
    bad=[i+1 for i,t in enumerate(te) if not 12<=len(t)<=75]
    if len(story.get('english',[]))!=10: sys.exit('english must have ten lines')
    if bad: sys.exit(f'lines {bad} should be 12-75 characters')
    if not 330<=total<=600: sys.exit(f'{total} Telugu characters in all: keep it between 330 and 600 for 50 seconds')
    if not te[0].startswith(HOOK): sys.exit(f'line 1 must start with "{HOOK}" and go straight to the surprise')
    for k in ('title','seed','world'):
        if not story.get(k): sys.exit(f'missing {k}')
    print(f'OK: {STORY} · {story["title"]} · {total} characters with the goodbye line')

def credits():
    need=sum(len(x[0]) for x in shots)+len(CTA)+60
    left=providers.credits_left()
    if left is None:
        print('Could not read the ElevenLabs balance (the key may lack the user_read permission): going ahead'); return
    print(f'ElevenLabs: {left} characters left, this story needs about {need}')
    if left<need: sys.exit(f'Not enough ElevenLabs characters this month ({left} left, {need} needed). No voice was made.')

def prompts():
    """ammamma/art/<id>/PROMPT.md: the ten picture prompts the ChatGPT agent draws from"""
    d=A/'art'/STORY; d.mkdir(parents=True, exist_ok=True)
    out=[f"# {story['title']} ({STORY})", '',
         'Draw TEN separate vertical pictures, 1024x1536 (portrait 2:3), one per shot below, in the SAME conversation so',
         'the characters stay identical in every picture. Save them as 01.png ... 10.png.', '',
         '**Look (every picture):** ' + brand['look'].replace('\n',' '), '',
         '**Characters and world (keep them exactly like this):** ' + story['world'].replace('\n',' '), '',
         'No text, letters, captions, logos or watermarks in any picture. Keep the lower quarter calm (subtitles go there).',
         'Family-friendly: nothing scary. Betaal is friendly and funny, never frightening.', '']
    for i,(_,scene,_) in enumerate(shots):
        out.append(f'{i+1:02}. {scene}')
    (d/'PROMPT.md').write_text('\n'.join(out)+'\n', encoding='utf-8')
    print(d/'PROMPT.md')

def ready():
    """exit 0 when all ten pictures are uploaded"""
    have=[i for i in range(1,11) if any((A/'art'/STORY/f'{i:02}{e}').exists() for e in ('.png','.jpg','.jpeg','.webp'))]
    print(f'{STORY}: {len(have)} of 10 pictures')
    sys.exit(0 if len(have)==10 else 3)

if __name__=='__main__':
    {'check':check,'prompts':prompts,'ready':ready,'credits':credits,'art':art,'voice':voice,'render':render,'preview':lambda:render(True),'verify':verify}[sys.argv[1]]()
