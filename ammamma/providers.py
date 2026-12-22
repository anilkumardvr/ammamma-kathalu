"""Independent adapters. Avoid logging response bodies, headers or credential values."""
import base64
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from urllib.parse import quote

import numpy as np

SR = 44100

def setting(key):
    value = os.environ.get(key, '').strip()
    if not value:
        raise SystemExit(f'Missing repository setting {key}')
    return value

def body_text(err):
    try: return err._ak_body
    except AttributeError: return ''

def post(url, headers, body, label, attempts=1):
    req = urllib.request.Request(url, json.dumps(body).encode(),
                                 {'Content-Type': 'application/json', **headers})
    for step in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=150) as reply:
                return reply.read()
        except urllib.error.HTTPError as err:
            message = f'{label}: HTTP {err.code}'
            raw = err.read().decode('utf-8','replace')
            err._ak_body = raw[:400].lower()
            try:
                detail = json.loads(raw).get('detail')
                reason = detail.get('status') or detail.get('message') if isinstance(detail, dict) else None
                if reason: message += f' [{str(reason)[:80]}]'
            except Exception:
                pass
            if err.code in (401,403):
                message += ' (check service permissions)'
            if err.code == 429:
                message += ' (check quota or rate limits)'
            if label=='Illustration' and err.code==429 and 'neuron' in message.lower()+body_text(err):
                os.environ['CF_SKIP']='1'
                raise OutOfQuota()
            if err.code not in (429,500,502,503,504) or step+1==attempts:
                raise SystemExit(message) from None
        except (TimeoutError, urllib.error.URLError):
            if step+1==attempts:
                raise SystemExit(f'{label}: connection failed') from None
        time.sleep(8*(step+1))

class OutOfQuota(Exception):
    pass

_LAST = [0.0]

def pollinations(prompt, seed):
    """free keyless FLUX on Pollinations (about one image per 45 s): the fallback when Cloudflare's free daily
    allowance is used up. It reads only the start of a prompt, so callers pass the short form."""
    key = os.environ.get('POLLINATIONS_API_KEY', '').strip()
    base = 'https://gen.pollinations.ai/image' if key else 'https://image.pollinations.ai/prompt'
    q = f'width=864&height=1536&seed={seed}&model=flux&nologo=true&private=true&referrer=ammamma-kathalu'
    url = f"{base}/{quote(prompt[:600], safe='')}?{q}"
    hdr = {'User-Agent': 'ammamma-kathalu/1.0', **({'Authorization': f'Bearer {key}'} if key else {})}
    gap = 3 if key else 47
    for step in range(5):
        wait = _LAST[0] + gap - time.time()
        if wait > 0: time.sleep(wait)
        _LAST[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=240) as r:
                data, kind = r.read(), r.headers.get('Content-Type', '')
            if kind.startswith('image/') and len(data) > 20000:
                return crop_mark(data)
        except urllib.error.HTTPError as err:
            if err.code in (401, 403): raise SystemExit(f'Pollinations: HTTP {err.code}') from None
        except (TimeoutError, urllib.error.URLError):
            pass
        time.sleep(gap)
    raise SystemExit('Pollinations: no image after 5 tries')

def crop_mark(data):
    """keyless Pollinations stamps a small mark in the bottom-left corner: trim the bottom 5 percent"""
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-vf', 'crop=iw:ih*0.95:0:0', '-f', 'image2pipe',
                          '-c:v', 'png', 'pipe:1'], input=data, capture_output=True)
    return pcm.stdout if pcm.returncode == 0 and pcm.stdout else data

def draw(prompt, seed, short=None):
    """Cloudflare Workers AI first; when its free daily allowance is used up (HTTP 429), Pollinations"""
    try:
        return cloudflare(prompt, seed)
    except OutOfQuota:
        print('Cloudflare free allowance used up: drawing on Pollinations', flush=True)
        return pollinations(short or prompt, seed)

def cloudflare(prompt, seed):
    account = quote(setting('CLOUDFLARE_ACCOUNT_ID'),safe='')
    if os.environ.get('CF_SKIP'): raise OutOfQuota()
    response = post(f'https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/@cf/black-forest-labs/flux-1-schnell',
                    {'Authorization': 'Bearer '+setting('CLOUDFLARE_API_TOKEN')},
                    {'prompt':prompt[:2048], 'steps':4, 'seed':seed}, 'Illustration',3)
    if response.startswith((b'\x89PNG', b'\xff\xd8', b'RIFF')):
        return response
    try:
        return base64.b64decode(json.loads(response)['result']['image'].split(',')[-1],validate=True)
    except (KeyError,TypeError,ValueError,AttributeError):
        raise SystemExit('Cloudflare returned no valid image. Check Workers AI configuration.') from None

def narrate(line):
    voice = quote(setting('AMMAMMA_VOICE_ID'),safe='')
    model = os.environ.get('AMMAMMA_MODEL', 'eleven_v3').strip() or 'eleven_v3'
    audio = post(f'https://api.elevenlabs.io/v1/text-to-speech/{voice}',
                 {'xi-api-key':setting('ELEVENLABS_API_KEY'),'Accept':'audio/mpeg'},
                 {'text':line,'language_code':'te','model_id':model},'Narration',2)
    pcm = subprocess.check_output(['ffmpeg','-v','error','-i','pipe:0','-ac','1',
                                   '-ar',str(SR),'-f','f32le','pipe:1'],input=audio)
    x = np.frombuffer(pcm,dtype='<f4')
    active = np.flatnonzero(np.abs(x)>.003)
    if not len(active):
        raise SystemExit('Voice provider returned silence')
    return x[max(0,active[0]-SR//25):active[-1]+SR//12]

def credits_left():
    """ElevenLabs characters left this month, or None if the key may not read the subscription"""
    req = urllib.request.Request('https://api.elevenlabs.io/v1/user/subscription',
                                 headers={'xi-api-key': setting('ELEVENLABS_API_KEY')})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read())
        return int(d['character_limit']) - int(d['character_count'])
    except Exception:
        return None
