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

def post(url, headers, body, label, attempts=1):
    req = urllib.request.Request(url, json.dumps(body).encode(),
                                 {'Content-Type': 'application/json', **headers})
    for step in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=150) as reply:
                return reply.read()
        except urllib.error.HTTPError as err:
            message = f'{label}: HTTP {err.code}'
            try:
                detail = json.loads(err.read().decode('utf-8','replace')).get('detail')
                reason = detail.get('status') or detail.get('message') if isinstance(detail, dict) else None
                if reason: message += f' [{str(reason)[:80]}]'
            except Exception:
                pass
            if err.code in (401,403):
                message += ' (check service permissions)'
            if err.code == 429:
                message += ' (check quota or rate limits)'
            if err.code not in (429,500,502,503,504) or step+1==attempts:
                raise SystemExit(message) from None
        except (TimeoutError, urllib.error.URLError):
            if step+1==attempts:
                raise SystemExit(f'{label}: connection failed') from None
        time.sleep(8*(step+1))

def draw(prompt, seed):
    account = quote(setting('CLOUDFLARE_ACCOUNT_ID'),safe='')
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
