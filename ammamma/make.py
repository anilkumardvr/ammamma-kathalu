"""Run from repository root. No publishing or Git operations."""
import json, os, re, subprocess as sp, sys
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
# long tales come in parts, one a day: part: [1, 3]
PART = story.get('part')
if PART is not None:
    if not (isinstance(PART,list) and len(PART)==2 and all(isinstance(x,int) for x in PART) and 1<=PART[0]<=PART[1]<=4 and PART[1]>1 and STORY.endswith(f'-p{PART[0]}')):
        sys.exit('part must be [number, total] with 2 to 4 parts, in a file named <id>-p<number>.yaml')
    if PART[0]<PART[1]: CTA = brand['continued'][PART[0] % len(brand['continued'])]
LABEL = ('చివరి భాగం' if PART[0]==PART[1] else ['మొదటి భాగం','రెండో భాగం','మూడో భాగం'][PART[0]-1]) if PART else ''
shots = story['shots']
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

def clip(i):
    """a ready-made animated clip for shot i (0-9), or None: ammamma/clips/<id>/NN.mp4 for one story,
    ammamma/clips/ammamma-opening.mp4 (Ammamma starts a story for the children) as the first shot of every Betaal tale, and
    ammamma/clips/betaal-ending.mp4 (Betaal flies back to the banyan tree) as the last shot of every Betaal tale.
    A part that goes on tomorrow ends on its own cliffhanger, so it keeps its own picture."""
    own = A/'clips'/STORY/f'{i+1:02}.mp4'
    if own.is_file(): return own
    opening, ending = A/'clips'/'ammamma-opening.mp4', A/'clips'/'betaal-ending.mp4'
    if i==0 and STORY.startswith('betaal') and opening.is_file(): return opening
    if i==9 and STORY.startswith('betaal') and not (PART and PART[0]<PART[1]) and ending.is_file(): return ending
    return None

FIT = 'scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920'

def clip_frames(src, n):
    """ffmpeg command giving exactly n frames of a clip: slowed by at most 15%, then the last frame is held"""
    length = float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(src)]))
    slow = min(1.15,max(1,n/30/length))
    return ['ffmpeg','-v','error','-i',str(src),'-an','-vf',f'setpts=PTS*{slow:.4f},fps=30,{FIT},tpad=stop=-1:stop_mode=clone',
            '-frames:v',str(n),'-pix_fmt','rgb24','-f','rawvideo','-']

def art():
    for i,(_,scene,_) in enumerate(shots):
        if clip(i):                                  # already animated: no picture to draw
            print(f'Shot {i+1}/10 uses {clip(i)}', flush=True)
            ff('-i',clip(i),'-vf',FIT,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo',WORK/f'{i}.rgb')
            continue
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

def pictures():
    art()
    cover_art(os.getenv('ART_SOURCE',''))

def cover_art(source):
    """the picture behind the thumbnail: its own drawing when there is one, else a strong shot of the story"""
    own = next((f for e in ('.png','.jpg','.jpeg','.webp') if (f:=A/'art'/STORY/f'cover{e}').exists()),None)
    data = own.read_bytes() if own else chatgpt.draw(10,story['cover'],story,brand['look'],Path('ak-art')/STORY) if source=='codex' and story.get('cover') else None
    if data:
        src = WORK/'cover.src'; src.write_bytes(data)
        ff('-i',src,'-vf','scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo',WORK/'cover.rgb')
    else:
        (WORK/'cover.rgb').write_bytes((WORK/'3.rgb').read_bytes())

def wrap(title):
    """one to three lines, as even as possible"""
    w = title.split(); best = [title]
    for cuts in [()]+[(i,) for i in range(1,len(w))]+[(i,j) for i in range(1,len(w)) for j in range(i+1,len(w))]:
        lines = [' '.join(w[x:y]) for x,y in zip((0,)+cuts,cuts+(len(w),))]
        if len(lines)>1 and max(map(len,best))<=11: break
        if max(map(len,lines))<max(map(len,best)): best = lines
    return best

def cover():
    """out/cover.jpg: the thumbnail. All lettering sits low, inside the middle 3:4 area that the profile grid shows."""
    px = np.frombuffer((WORK/'cover.rgb').read_bytes(),np.uint8).reshape(1920,1080,3).astype(np.float32)
    lines = wrap(story['title'])
    size = int(min(300,940/(.225*max(map(len,lines)))))
    pitch = int(size*.66); last = 1470; first = last-pitch*(len(lines)-1)
    top = first-pitch*(1.7 if LABEL else 1)
    shade = 1-.88*np.clip((np.arange(1920,dtype=np.float32)-top+260)/420,0,1)
    tint = np.array([42,10,34],np.float32)                 # deep plum, the channel's own colour
    px = px*shade[:,None,None]+tint*(1-shade)[:,None,None]*.9
    (WORK/'cover2.rgb').write_bytes(np.clip(px,0,255).astype(np.uint8).tobytes())
    ass = f"""[Script Info]
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Ramabhadra,{size},&H0055D0FF,&H00FFFFFF,&H00220A2A,&H90000000,0,0,0,0,100,100,0,0,1,12,6,5,0,0,0,1
Style: Name,Ramabhadra,120,&H00FFFFFF,&H00FFFFFF,&H00220A2A,&H90000000,0,0,0,0,100,100,0,0,1,6,2,5,0,0,0,1
Style: Part,Noto Sans Telugu,68,&H00220A2A,&H00FFFFFF,&H0055D0FF,&H0055D0FF,-1,0,0,0,100,100,0,0,3,18,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    say = lambda style,y,text: f'Dialogue: 0,0:00:00.00,0:00:09.00,{style},,0,0,0,,{{\\pos(540,{int(y)})}}{text}\n'
    for i,line in enumerate(lines):
        # the Telugu display font has no digits or punctuation: those come from Noto, at a matching height
        ass += say('Title',first+i*pitch,re.sub(r'[0-9?!.,:;-]+',lambda m:f'{{\\fs{int(size*.55)}}}{m[0]}{{\\fs{size}}}',line))
    ass += say('Name',1625,brand['name'])
    if LABEL: ass += say('Part',first-pitch*.98,LABEL)
    (WORK/'cover.ass').write_text(ass)
    ff('-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-i',WORK/'cover2.rgb','-vf',f'ass={WORK}/cover.ass:fontsdir={A}/fonts','-frames:v','1','-q:v','2',OUT/'cover.jpg')
    print('Thumbnail ready')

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
Style: Follow,Noto Sans Telugu,64,&H0047D7FF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,5,90,90,0,1
Style: Brand,Noto Sans Telugu,46,&H00A6E8FF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,8,50,50,135,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass+=f"Dialogue: 0,0:00:00.00,0:00:50.00,Brand,,0,0,0,,{brand['name']}{' · '+LABEL if LABEL else ''}\n"
    for i,(line,_,_) in enumerate(shots):
        end=cta_at if (i==len(shots)-1 and cta_at) else cuts[i+1]
        words=lines[i].get('words') if lines else None
        ass+=caption(line,words and [[a/speed,b/speed] for a,b in words],cuts[i],end,'Caption')
    if cta_at:
        low='\\an2\\pos(540,1590)' if clip(9) else ''        # below the faces of the ending clip
        ass+=f'Dialogue: 0,{stamp(cta_at)},{stamp(1500)},Follow,,0,0,0,,{{{low}\\fad(150,0)}}{CTA}\n'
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
    args+=['-vf',f"eq=contrast=1.05:saturation=1.08,colorbalance=rh=0.03:gh=0.015:bs=0.03,vignette=PI/5,ass={WORK}/titles.ass,fade=in:d=0.35,fade=out:st=49.4:d=0.6",
           '-c:v','libx264','-preset','veryfast','-threads','3','-crf','17','-pix_fmt','yuv420p',
           '-c:a','aac','-movflags','+faststart','-t','50',str(OUT/'short.mp4')]
    FS=1080*1920*3; X=12              # 0.4 s crossfade into each next shot, total stays exactly 1500 frames
    with sp.Popen(args,stdin=sp.PIPE) as enc:
        tail=[]
        for i,(_,_,effect) in enumerate(shots):
            n=cuts[i+1]-cuts[i]+(X if i<len(shots)-1 else 0)
            moving=clip(i)
            with (WORK/f'{i}.rgb').open('rb') as src:
                cam=sp.Popen(clip_frames(moving,n) if moving else [str(WORK/'camera'),str(n),str(i),effect,str(story['seed'])],
                             stdin=sp.DEVNULL if moving else src,stdout=sp.PIPE)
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
    if PART: meta['part'],meta['label']=PART,LABEL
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
    flow=story.get('flow')
    if flow is not None and not (isinstance(flow,dict) and flow.get('shot') in range(2,10) and isinstance(flow.get('motion'),str) and 20<=len(flow['motion'])<=400):
        sys.exit('flow needs shot (2-9) and motion (one English sentence, 20-400 characters)')
    if story.get('kind') and not (isinstance(story.get('cover'),str) and len(story['cover'])>=20):
        sys.exit('cover is missing: describe the thumbnail picture in one English line')
    # never the same story twice (the parts of one tale may of course share words)
    tale=STORY.rsplit('-p',1)[0] if PART else STORY
    mine=set(' '.join(te[2:9]).split())
    for f in [*(A/'stories').glob('*.yaml'),A/'fireflies.yaml',A/'seed.yaml']:
        if f.stem==STORY or (PART and f.stem.rsplit('-p',1)[0]==tale): continue
        other=yaml.safe_load(f.read_text(encoding='utf-8'))
        theirs=set(' '.join(x[0] for x in other['shots'][2:9]).split())
        if other['title'].strip()==story['title'].strip() or len(mine&theirs)>.4*min(len(mine),len(theirs)):
            sys.exit(f'too close to the earlier story {f.stem}: tell a different tale')
    if PART:
        for k in range(1,PART[1]+1):
            f=A/'stories'/f'{tale}-p{k}.yaml'
            if not f.is_file() or yaml.safe_load(f.read_text(encoding='utf-8')).get('part')!=[k,PART[1]]: sys.exit(f'{f.name} is missing or has a different part total')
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
    if story.get('cover'): out.append(f"cover. (save as cover.png) {story['cover']}")
    (d/'PROMPT.md').write_text('\n'.join(out)+'\n', encoding='utf-8')
    print(d/'PROMPT.md')

def ready():
    """exit 0 when every shot has its picture or clip"""
    have=[i for i in range(1,11) if clip(i-1) or any((A/'art'/STORY/f'{i:02}{e}').exists() for e in ('.png','.jpg','.jpeg','.webp'))]
    print(f'{STORY}: {len(have)} of 10 pictures')
    sys.exit(0 if len(have)==10 else 3)

if __name__=='__main__':
    {'check':check,'prompts':prompts,'ready':ready,'credits':credits,'art':pictures,'cover':cover,'voice':voice,'render':render,'preview':lambda:render(True),'verify':verify}[sys.argv[1]]()
