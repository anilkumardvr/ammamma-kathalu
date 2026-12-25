"""A short sound sample of the character voices, for the owner to judge: python ammamma/casting.py sample
Ammamma tells, every character speaks the own words. Nothing here touches a story."""
import base64, json, os, subprocess, sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
import providers as p

# library voices that speak Telugu; "tone" = an ffmpeg filter on top
GHOST = 'asetrate=44100*1.10,aresample=44100,atempo=0.94,aecho=0.85:0.6:45|95:0.22|0.12'
CHILD = 'asetrate=44100*1.13,aresample=44100,atempo=0.92'
CAST = dict(
    ammamma=(None,None),
    betaal=('f4UZfBDD7d4QR1DcXAMf',GHOST),          # Sai Datta, Dramatic Telugu Audiobook
    betaal2=('ZoV3Y9cqdke2p8nzz7XP',GHOST),         # Vagmin, Immersive Telugu Narrator
    vikram=('RoLT1qx7XJRXxWSIG5hS',None),           # Bharadwaj, Profound Telugu Mythology
    man=('ge94MQm6fYaUCnxz1us6',None),              # Srinu, Energetic, Confident Telugu
    elder=('EohubqvAiTiSkWCp1vu7',None),            # Srirama V, Warm Professor
    child=('oyjIr5XAhIyRjfNq6spl',CHILD))           # Chaitra G, Expressive & Lively

WARN = '[low mysterious voice] విక్రమార్కా, నువ్వు నోరు విప్పి మాట్లాడావంటే, [mischievously] నేను ఎగిరిపోతాను! [laughing] హహహ!'
SCENE = [
    ('elder','[surprised] అరే! గిన్నె ఖాళీ! లడ్డూలు ఏవి?'), ('ammamma','అని అడిగారు రాజు గారు.'),
    ('man','[nervous] రాజా, ఆ కోతే అన్నీ తినేసింది!'), ('ammamma','అని అబద్ధం చెప్పాడు భీమన్న. అప్పుడు చిన్ని ముందుకొచ్చింది.'),
    ('child','[curious] రాజా, కోతి తింటే, గిన్నె మీద మూత మళ్లీ ఎవరు పెట్టారు?'),
    ('ammamma','కథ ముగించి బేతాళుడు అడిగాడు:'), ('betaal','[mischievously] విక్రమార్కా, వీళ్లలో అందరికంటే తెలివైనవాళ్లు ఎవరు?'),
    ('vikram','చిన్నియే! ఒక్కతే మూత సంగతి గమనించి, నిజం కనిపెట్టింది.'),
    ('betaal','నిజమే విక్రమార్కా, సరిగ్గా చెప్పావు! [laughing] కానీ నువ్వు నోరు విప్పావు! మాట్లాడకూడదని మన షరతు కదా!')]

def say(who, text, tries=3):
    """a line that comes out too fast has lost words: it is spoken again"""
    for n in range(tries):
        y = take(who,text,n)
        if len(y)/p.SR >= .055*len(p.plain(text)): return y
        print(f"{who}: too short, once more")
    raise SystemExit("still too short")

def take(who, text, seed):
    voice, tone = CAST[who]; voice = voice or p.setting('AMMAMMA_VOICE_ID')
    r = json.loads(p.eleven(f'text-to-speech/{voice}/with-timestamps',{'text':text,'language_code':'te','model_id':'eleven_v3','seed':seed+1},f'Voice {who}'))
    x = base64.b64decode(r['audio_base64'])
    if tone: x = subprocess.run(['ffmpeg','-v','error','-i','pipe:0','-ar','44100','-af',tone,'-f','wav','pipe:1'],input=x,capture_output=True,check=True).stdout
    y = p.decode(x).astype(np.float64); on = np.flatnonzero(np.abs(y)>.003); y = y[max(0,on[0]-1500):on[-1]+4000]
    y *= .09/np.sqrt(np.mean(y**2)); print(who,round(len(y)/p.SR,1),'s'); return np.clip(y,-.95,.95)

def join(turns, name, gap=.3):
    out = []
    for who,text in turns:
        try: out += [say(who,text),np.zeros(int(gap*p.SR))]
        except SystemExit as e: print(f'{who}: {e}')
    if out:
        wavfile.write('casting/x.wav',p.SR,(np.concatenate(out)*32000).astype(np.int16))
        subprocess.run(['ffmpeg','-v','error','-y','-i','casting/x.wav','-b:a','160k',f'casting/{name}.mp3'],check=True); os.remove('casting/x.wav')

if __name__=='__main__':
    print(sum(len(t) for _,t in SCENE)+2*len(WARN),'characters')
    join(SCENE,'Ladoo story sample')
