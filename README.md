# అమ్మమ్మ కథలు • Ammamma Kathalu

A Telugu storytelling channel that runs by itself: a grandmother tells children a new animated story every evening.
[Instagram](https://www.instagram.com/ammammakathaluworld/)

## How a story is made

| Step | What happens | Where |
|---|---|---|
| 1. Write | Claude writes the next tale from `ammamma/tales.yml` by the rules in `CLAUDE.md`; a check rejects repeats | `ammamma-daily.yml` |
| 2. Draw | ChatGPT draws every picture and the thumbnail | private studio, `studio/draw.yml` |
| 3. Speak | ElevenLabs speaks Ammamma and each character, with word timing for the captions | `ammamma-render.yml` |
| 4. Render | Camera moves, light, rain and mist, music and sounds are added in code (Python, C++, FFmpeg) | `ammamma-render.yml` |
| 5. Post | Instagram and YouTube, two a day at 6:30 pm and 9 pm India time | `ammamma-post.yml` |

At the weekend there are two long widescreen ghost stories as well (`weekend.yml`, rules in `WEEKEND.md`).
Every step tells the owner in a GitHub notice; closing a "Ready" notice stops that post.

## The quality gate

No video goes out because it is its turn. It goes out because it was checked: [quality/README.md](quality/README.md) explains every check and setting.

```
timer → topic → brief for the writer → script → is it new? (one rewrite) → second reader checks story and Telugu → pictures → voice → music and sounds
      → video → another Claude judges the finished video → gate: hard checks + 100 points → approved | waits for you | rejected
      → Instagram and YouTube → history/ → numbers of the channel, which the next writer sees
```

| You get | What to do |
|---|---|
| 🎬 or "queued" | nothing; it goes out at its time |
| 🟡 Not published, please look | watch it in the release named there. Good enough? Actions → **Quality: approve a video** → its name and why. Otherwise leave it: nothing happens |
| a hard check failed (rights, labels, facts, copy, broken file) | it can't be approved by hand; correct the story and make it again |

Try it without publishing anything: Actions → **Quality: dry run** (or `python -m quality dry-run <story> <video.mp4>`).

## Folders

| Path | Content |
|---|---|
| `ammamma/make.py` | the video maker: check, voice, render, verify |
| `ammamma/draw.py`, `chatgpt.py`, `studio.py` | the pictures: drawing them, and bringing them here from the studio |
| `ammamma/providers.py` | ElevenLabs voices, sounds and music |
| `ammamma/publish.py`, `youtube.py`, `yt_api.py`, `weekend.py` | posting and notices |
| `ammamma/stories/` | the stories; `tales.yml` ideas, `waiting.txt` next in line, `done.txt` finished |
| `ammamma/brand.yaml`, `brand/`, `talking/`, `sounds/`, `fonts/` | the look and the fixed clips and sounds of the channel |
| `quality/` | the gate before publishing: originality, rights, quality, labels, numbers |
| `history/` | what the channel remembers: every story, held and approved videos, daily numbers |
| `tests/` | `python -m unittest discover -s tests` |
| `timer/worker.js` | Cloudflare timer that starts the posts on the minute |

## Why there is a private studio

The pictures are drawn with the owner's own ChatGPT plan. That sign-in must never be used in a public repository, so it lives only in
the private repository `ammamma-kathalu-studio`. This repository starts it, waits, and takes the pictures from the release `art-<story>`.
The studio draws four pictures at once on GitHub's smallest machine, because private repositories pay for minutes.

To renew the sign-in, on a computer with Codex and the GitHub CLI:

```sh
export CODEX_HOME="$HOME/.codex-ammamma"
mkdir -p "$CODEX_HOME" && echo 'cli_auth_credentials_store = "file"' > "$CODEX_HOME/config.toml"
codex login
gh secret set CODEX_AUTH_JSON --repo anilkumardvr/ammamma-kathalu-studio < "$CODEX_HOME/auth.json" && rm "$CODEX_HOME/auth.json"
```

## Settings

All keys are in Settings → Secrets and variables → Actions. None is in the code.

| Name | Kind | Purpose |
|---|---|---|
| `ELEVENLABS_API_KEY` | Secret | voices, sounds, music |
| `CLAUDE_CODE_OAUTH_TOKEN` | Secret | writing the stories |
| `INSTAGRAM_TOKEN` | Secret | posting to Instagram; with the permission `instagram_manage_insights` also its numbers |
| `YOUTUBE_SIGNIN` | Secret | uploading to YouTube; with the permission `yt-analytics.readonly` also watch time |
| `SECRETS_TOKEN` | Secret | key for this repository and its studio only (Actions, Contents, Secrets) |
| `AMMAMMA_VOICE_ID` | Variable | the storyteller's voice |
| `AMMAMMA_SCHEDULE` | Variable | `on` makes the daily stories |
| `AMMAMMA_POST` | Variable | `on` posts them |

`check-setup.yml` tells which of them work, without showing any value.

## Making a story by hand

Python 3.12, FFmpeg with libass, g++ with OpenMP and the Noto Sans Telugu fonts:

```sh
pip install numpy scipy pyyaml pillow
STORY=katha-10-the-mango-tree python ammamma/make.py check
```
