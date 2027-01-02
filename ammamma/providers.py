"""Independent adapters. Avoid logging response bodies, headers or credential values."""

import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from quality import audio

SR = 44100
HEADERS = {}  # of the last answer of ElevenLabs: what it cost and its id


def setting(key):
    value = os.environ.get(key, '').strip()
    if not value:
        raise SystemExit(f'Missing repository setting {key}')
    return value


def body_text(err):
    try:
        return err._ak_body
    except AttributeError:
        return ''


def post(url, headers, body, label, attempts=1):
    req = urllib.request.Request(url, json.dumps(body).encode(), {'Content-Type': 'application/json', **headers})
    for step in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=150) as reply:
                data = reply.read()
                HEADERS.clear()
                HEADERS.update(reply.headers.items())
                cost = reply.headers.get('character-cost')
                if cost:
                    print(f'{label}: {cost} credits', flush=True)
                return data
        except urllib.error.HTTPError as err:
            message = f'{label}: HTTP {err.code}'
            raw = err.read().decode('utf-8', 'replace')
            err._ak_body = raw[:400].lower()
            try:
                detail = json.loads(raw).get('detail')
                reason = detail.get('status') or detail.get('message') if isinstance(detail, dict) else None
                if reason:
                    message += f' [{str(reason)[:80]}]'
            except Exception:
                pass
            if err.code in (401, 403):
                message += ' (check service permissions)'
            if err.code == 429:
                message += ' (check quota or rate limits)'
            if label == 'Illustration' and err.code == 429 and 'neuron' in message.lower() + body_text(err):
                os.environ['CF_SKIP'] = '1'
                raise OutOfQuota()
            if err.code not in (429, 500, 502, 503, 504) or step + 1 == attempts:
                raise SystemExit(message) from None
        except (TimeoutError, urllib.error.URLError):
            if step + 1 == attempts:
                raise SystemExit(f'{label}: connection failed') from None
        time.sleep(8 * (step + 1))


class OutOfQuota(Exception):
    pass


_LAST = [0.0]


def pollinations(prompt, seed):
    """free keyless FLUX on Pollinations (about one image per 45 s): the fallback when Cloudflare's free daily
    allowance is used up. It reads only the start of a prompt, so callers pass the short form."""
    key = os.environ.get('POLLINATIONS_API_KEY', '').strip()
    base = 'https://gen.pollinations.ai/image' if key else 'https://image.pollinations.ai/prompt'
    q = f'width=864&height=1536&seed={seed}&model=flux&nologo=true&private=true&referrer=ammamma-kathalu'
    url = f'{base}/{quote(prompt[:600], safe="")}?{q}'
    hdr = {'User-Agent': 'ammamma-kathalu/1.0', **({'Authorization': f'Bearer {key}'} if key else {})}
    gap = 3 if key else 47
    for step in range(5):
        wait = _LAST[0] + gap - time.time()
        if wait > 0:
            time.sleep(wait)
        _LAST[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=240) as r:
                data, kind = r.read(), r.headers.get('Content-Type', '')
            if kind.startswith('image/') and len(data) > 20000:
                return crop_mark(data)
        except urllib.error.HTTPError as err:
            if err.code in (401, 403):
                raise SystemExit(f'Pollinations: HTTP {err.code}') from None
        except (TimeoutError, urllib.error.URLError):
            pass
        time.sleep(gap)
    raise SystemExit('Pollinations: no image after 5 tries')


def crop_mark(data):
    """keyless Pollinations stamps a small mark in the bottom-left corner: trim the bottom 5 percent"""
    pcm = subprocess.run(
        [
            'ffmpeg',
            '-v',
            'error',
            '-i',
            'pipe:0',
            '-vf',
            'crop=iw:ih*0.95:0:0',
            '-f',
            'image2pipe',
            '-c:v',
            'png',
            'pipe:1',
        ],
        input=data,
        capture_output=True,
    )
    return pcm.stdout if pcm.returncode == 0 and pcm.stdout else data


def draw(prompt, seed, short=None):
    """Cloudflare Workers AI first; when its free daily allowance is used up (HTTP 429), Pollinations"""
    try:
        return cloudflare(prompt, seed)
    except OutOfQuota:
        print('Cloudflare free allowance used up: drawing on Pollinations', flush=True)
        return pollinations(short or prompt, seed)


def cloudflare(prompt, seed):
    account = quote(setting('CLOUDFLARE_ACCOUNT_ID'), safe='')
    if os.environ.get('CF_SKIP'):
        raise OutOfQuota()
    response = post(
        f'https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/@cf/black-forest-labs/flux-1-schnell',
        {'Authorization': 'Bearer ' + setting('CLOUDFLARE_API_TOKEN')},
        {'prompt': prompt[:2048], 'steps': 4, 'seed': seed},
        'Illustration',
        3,
    )
    if response.startswith((b'\x89PNG', b'\xff\xd8', b'RIFF')):
        return response
    try:
        return base64.b64decode(json.loads(response)['result']['image'].split(',')[-1], validate=True)
    except (KeyError, TypeError, ValueError, AttributeError):
        raise SystemExit('Cloudflare returned no valid image. Check Workers AI configuration.') from None


CACHE = Path('ak-audio')


def eleven(path, body, label, kind='narration', own=''):
    """One ElevenLabs request. Replies are kept in ak-audio, so a rerun never pays twice for the same sound.
    own: the story whose own piece this is, so that no two stories ever share one"""
    key = hashlib.sha256(json.dumps([path, body] + [own] * bool(own), sort_keys=True).encode()).hexdigest()[:24]
    kept = CACHE / key
    fixed = Path(__file__).parent / 'voice' / f'{key}.json'  # the recordings that Ammamma's talking clips belong to
    if fixed.is_file():
        audio.used(fixed, 'fixed line', library=True)
        return fixed.read_bytes()
    if not kept.is_file():
        audio.before(path, body)
        data = post(
            f'https://api.elevenlabs.io/v1/{path}', {'xi-api-key': setting('ELEVENLABS_API_KEY')}, body, label, 2
        )
        CACHE.mkdir(exist_ok=True)
        kept.write_bytes(data)
        audio.paid(kept, path, body, HEADERS)
    audio.used(kept, kind, body=body)
    return kept.read_bytes()


def decode(audio, channels=1):
    pcm = subprocess.check_output(
        ['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-ac', str(channels), '-ar', str(SR), '-f', 'f32le', 'pipe:1'],
        input=audio,
    )
    return np.frombuffer(pcm, dtype='<f4')


DIRECTION = re.compile(r'\[[a-z ,]+\]')

WHO = re.compile(r'\{([a-z]+)\}')


def plain(line):
    """the line as it is heard, without voice directions such as [laughs] and speaker marks such as {betaal}"""
    return ' '.join(DIRECTION.sub(' ', WHO.sub(' ', line)).split())


def turns(line):
    """[(speaker, words), ...]: a line belongs to Ammamma until a mark such as {betaal} hands it over"""
    bits = WHO.split(line)
    out = [('ammamma', bits[0])] + list(zip(bits[1::2], bits[2::2]))
    return [(who, ' '.join(t.split())) for who, t in out if plain(t)]


def spoken(line, times):
    """the timing of the heard words only: ElevenLabs may or may not count the words of a direction"""
    if not times:
        return None
    if len(times) == len(plain(line).split()):
        return times
    if len(times) != len(line.split()):
        return None
    out, inside = [], False
    for w, t in zip(line.split(), times):
        if w.startswith('['):
            inside = True
        if not inside:
            out.append(t)
        if w.endswith(']'):
            inside = False
    return out if len(out) == len(plain(line).split()) else None


def words(alignment):
    """[[start, end], ...] for each space-separated word, or None when the timing is unusable"""
    try:
        out, fresh = [], True
        for c, a, b in zip(
            alignment['characters'],
            alignment['character_start_times_seconds'],
            alignment['character_end_times_seconds'],
            strict=True,
        ):
            if c.isspace():
                fresh = True
            elif fresh:
                out.append([a, b])
                fresh = False
            else:
                out[-1][1] = b
        return out
    except (KeyError, TypeError, ValueError):
        return None


def dialogue(line, voices):
    """a line in which characters speak their own words: every turn in its own voice, equally loud, joined with a short breath"""
    out, times, at = [], [], 0.0
    for who, text in turns(line):
        x, t = narrate(text, voices[who] if who != 'ammamma' else {})
        x = x * min(0.09 / max(1e-6, float(np.sqrt(np.mean(x**2)))), 0.95 / max(1e-6, float(np.max(np.abs(x)))))
        times = times + [[a + at, b + at] for a, b in t] if t and times is not None else None
        rest = np.zeros(int(0.14 * SR), x.dtype)
        out += [x, rest]
        at += (len(x) + len(rest)) / SR
    return np.concatenate(out[:-1]), times


TELLER = {}  # her pitch, pace and room for such a story: brand.yaml's weekend_teller
MOOD = ''  # how Ammamma tells the whole story, as a voice direction: make.py sets it for the weekend ghost stories


LISTEN_ALL = False  # make.py: `listen: all` in the story file


def narrate(line, cast=None):
    """one voice. A character's line that comes out far too fast has lost words, and sometimes the voice says a word twice: then it is spoken again"""
    if not cast and MOOD and not line.startswith('['):
        line = MOOD + ' ' + line
    best = None
    for seed in range(3):
        got = speak(line, cast, seed)
        short = bool(cast) and len(got[0]) / SR < 0.055 * len(plain(line))
        twice = [] if short else stumbles(line, got[0], cast, seed)
        faults = (short, sum(map(len, twice)), -len(got[0]) if short else 0)
        if best is None or faults < best[0]:
            best = (faults, got)
        if not short and not twice:
            break
        print(
            'A line came out too short: once more' if short else f'Spoken twice: {" ".join(twice)}. Once more',
            flush=True,
        )
    return best[1]


def request(line, cast=None, seed=0):
    voice = quote(cast['id'] if cast else setting('AMMAMMA_VOICE_ID'), safe='')
    model = os.environ.get('AMMAMMA_MODEL', 'eleven_v3').strip() or 'eleven_v3'
    body = {'text': line, 'language_code': 'te', 'model_id': model}
    if seed:
        body['seed'] = seed
    return f'text-to-speech/{voice}/with-timestamps', body


def unrecorded(line, voices):
    """the characters of this line that still have to be spoken: recordings of an earlier run cost nothing"""
    n = 0
    for who, words_ in turns(line):
        body = list(request(words_, voices[who] if who != 'ammamma' else None))
        key = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:24]
        if not (CACHE / key).is_file() and not (Path(__file__).parent / 'voice' / f'{key}.json').is_file():
            n += len(words_)
    return n


def stumbles(line, x, cast, seed):
    """the words that are heard twice although the script has them once. Each recording is listened to only once"""
    key = hashlib.sha256(json.dumps(list(request(line, cast, seed)), sort_keys=True).encode()).hexdigest()[:24]
    if (Path(__file__).parent / 'voice' / f'{key}.json').is_file():
        return []  # the kept recordings of the talking clips
    if not LISTEN_ALL and audio.echo(x, SR) < audio.config.settings()['audio']['echo']:
        return []
    f = CACHE / f'{key}.heard'
    said = f.read_text(encoding='utf-8') if f.is_file() else audio.hear(x, SR)
    if said is None:
        return []
    CACHE.mkdir(exist_ok=True)
    f.write_text(said, encoding='utf-8')
    return audio.doubled(said, plain(line))


def faster(x, times, speed):
    """the same voice at a quicker pace, with its word timing"""
    pcm = subprocess.run(
        [
            'ffmpeg',
            '-v',
            'error',
            '-f',
            'f32le',
            '-ar',
            str(SR),
            '-ac',
            '1',
            '-i',
            'pipe:0',
            '-af',
            f'atempo={speed}',
            '-f',
            'f32le',
            'pipe:1',
        ],
        input=np.asarray(x, '<f4').tobytes(),
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(pcm, dtype='<f4'), times and [[a / speed, b / speed] for a, b in times]


def tone(audio, cast):
    """a character's pitch, pace and echo, and how much longer the sound became"""
    pitch, tempo = cast.get('pitch', 1), cast.get('tempo', 1)
    if pitch == 1 and tempo == 1 and not cast.get('echo') and not cast.get('room'):
        return decode(audio), 1.0
    f = f'aresample={SR},asetrate={int(SR * pitch)},aresample={SR},atempo={tempo}' + (
        ',aecho=0.85:0.6:45|95:0.22|0.12'
        if cast.get('echo')
        else ',aecho=0.9:0.7:70|150|260:0.13|0.09|0.05'
        if cast.get('room')
        else ''
    )
    pcm = subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-af', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', 'pipe:1'],
        input=audio,
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(pcm, dtype='<f4'), 1 / (pitch * tempo)


def speak(line, cast=None, seed=0):
    """the spoken line and the start and end of each of its words, in seconds"""
    path, body = request(line, cast, seed)
    reply = json.loads(eleven(path, body, 'Narration'))
    x, slow = tone(base64.b64decode(reply['audio_base64']), cast or TELLER)
    active = np.flatnonzero(np.abs(x) > 0.003)
    if not len(active):
        raise SystemExit('Voice provider returned silence')
    first = max(0, active[0] - SR // 25)
    x = x[first : active[-1] + SR // 12]
    times = spoken(line, words(reply.get('alignment')))
    if not times:
        print('No word timing for this line: its caption is shown whole', flush=True)
        return x, None
    end = len(x) / SR
    times = [[a * slow, b * slow] for a, b in times]
    return x, [[min(end, max(0, a - first / SR)), min(end, max(0, b - first / SR))] for a, b in times]


def extra(path, body, label, kind, own=''):
    """music or a sound effect. Without it there is no video: nothing else is ever put in its place"""
    data = eleven(path, body, label, kind, own)
    try:
        x = decode(data)
        if len(x) > SR // 4 and np.isfinite(x).all() and np.max(np.abs(x)) > 0.01:
            return x
    except subprocess.CalledProcessError:
        pass
    key = hashlib.sha256(json.dumps([path, body] + [own] * bool(own), sort_keys=True).encode()).hexdigest()[:24]
    (CACHE / key).unlink(missing_ok=True)
    raise SystemExit(f'{label} from ElevenLabs is unusable: the next start asks again')


def music(prompt, seconds=50, own=''):
    return extra(
        'music',
        {
            'prompt': prompt,
            'music_length_ms': seconds * 1000,
            'model_id': 'music_v2_5',
            'force_instrumental': True,
        },
        'Music',
        'music',
        own,
    )


def sound(prompt):
    return extra(
        'sound-generation',
        {
            'text': prompt + '. Natural sound effect, no music, no speech.',
            'duration_seconds': 4,
            'prompt_influence': 0.5,
            'model_id': 'eleven_text_to_sound_v3',
        },
        'Sound effect',
        'sound effect',
    )


def credits_left():
    """ElevenLabs characters left this month, or None if the key may not read the subscription"""
    req = urllib.request.Request(
        'https://api.elevenlabs.io/v1/user/subscription', headers={'xi-api-key': setting('ELEVENLABS_API_KEY')}
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read())
        return int(d['character_limit']) - int(d['character_count'])
    except Exception:
        return None
