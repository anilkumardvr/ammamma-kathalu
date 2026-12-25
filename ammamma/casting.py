"""Find voices for the characters. python ammamma/casting.py list: what the plan allows, the account's voices, library matches"""
import json, os, sys, urllib.error, urllib.request
from urllib.parse import urlencode

def get(path):
    r = urllib.request.Request('https://api.elevenlabs.io/v1/'+path,headers={'xi-api-key':os.environ['ELEVENLABS_API_KEY']})
    try:
        with urllib.request.urlopen(r,timeout=60) as f: return json.load(f)
    except urllib.error.HTTPError as e:
        try: d = json.load(e).get('detail'); d = d.get('status') if isinstance(d,dict) else ''
        except Exception: d = ''
        print(f'{path.split("?")[0]}: HTTP {e.code} {d}'); return {}

def show(v):
    print(json.dumps({k:v.get(k) for k in ('name','voice_id','public_owner_id','language','accent','gender','age','descriptive','use_case','category','rate','fiat_rate','free_users_allowed','live_moderation_enabled','cloned_by_count','usage_character_count_1y','verified_languages','preview_url')}
                     | {'about':(v.get('description') or '')[:260]},ensure_ascii=False))

def library(**q):
    print('\n## '+str(q)); seen = get('shared-voices?'+urlencode(dict(page_size=60,**q))).get('voices',[])
    print(len(seen),'found')
    for v in seen: show(v)

if __name__=='__main__':
    s = get('user/subscription')
    print({k:s.get(k) for k in ('tier','character_count','character_limit','voice_slots_used','voice_limit','professional_voice_slots_used','can_use_instant_voice_cloning','next_character_count_reset_unix')})
    for v in get('voices').get('voices',[]): print('mine:',v['name'],v['voice_id'],v.get('category'),v.get('labels'))
    library(language='te'); library(language='te',age='young'); 
    for w in ('ghost','goblin','trickster','spooky mischievous','king royal deep Indian','Telugu','Indian child','Indian storyteller old man'): library(search=w)
