# అమ్మమ్మ కథలు • Ammamma Kathalu

Independent Telugu story renderer. Only manual runs are enabled. It creates a private Actions artifact with short.mp4 and meta.json for 14 days. There is no social posting or external repository checkout.

## Start

Use this directory as the root of a private GitHub repository, including .github and .gitignore. If you use the GitHub CLI on an authenticated computer, you can create a new repository from the extracted directory with the commands below. Skip these commands for an existing repository.

```sh
git init -b main
git add .github .gitignore README.md ammamma
git commit -m 'Add Ammamma Kathalu renderer and two original stories'
gh repo create ammamma-kathalu --private --source=. --remote=origin --push
```

Configure Settings → Secrets and variables → Actions inside the new repository.

| Name | Kind | Purpose |
|---|---|---|
| CLOUDFLARE_ACCOUNT_ID | Variable | Workers AI account |
| CLOUDFLARE_API_TOKEN | Secret | Workers AI access for illustrations |
| AMMAMMA_VOICE_ID | Variable | Choose a Telugu storyteller voice |
| ELEVENLABS_API_KEY | Secret | Speech generation |

Keep keys out of source control, logs and chat. For independently billed usage use separate service accounts or quotas. A separate GitHub project alone does not isolate usage limits on the same provider account.

Run Actions → Ammamma Kathalu → Run workflow → fireflies → enable narration. The other story is seed. With narration disabled the video contains music and captions only. Fireflies includes ten illustrated shots in two PNG sheets and needs no Cloudflare credentials. For stories without bundled artwork, either mode makes up to ten illustration requests plus transient retries unless you supply your own PNGs in ammamma/art/fireflies/01.png through 10.png or ammamma/art/seed/01.png through 10.png. Narration uses ten speech requests. Review before sharing.

## Local use

Install Python 3.12, numpy, scipy, pyyaml, FFmpeg with libass, g++ with OpenMP and Noto Sans Telugu fonts. Set the same environment variables locally. Run from this folder.

```sh
export STORY=fireflies
python ammamma/make.py art
python ammamma/make.py voice
python ammamma/make.py render
python ammamma/make.py verify
```

For a music-only render run preview instead of voice and render. The renderer fails on unusable audio or unsafe tempo changes rather than trimming words. It uses moving camera shots, illuminated particles, mist and rain over individual illustrations. It does not animate facial expressions or guarantee consistency between generated frames.

## Daily Vikram–Betaal stories (ChatGPT pictures)

1. **Ammamma Kathalu daily story** (every day 06:13 UTC): Claude writes the next tale from `ammamma/tales.yml` into
   `ammamma/stories/<id>.yaml` and the ten picture prompts into `ammamma/art/<id>/PROMPT.md`, and adds the id to
   `ammamma/waiting.txt`. Needs the secret `CLAUDE_CODE_OAUTH_TOKEN`.
2. **ChatGPT agent** (a scheduled task in ChatGPT): takes the first id in `ammamma/waiting.txt`, draws the ten pictures
   from its `PROMPT.md` and uploads them as `01.png` … `10.png` into `ammamma/art/<id>/` in ONE commit.
3. **Ammamma Kathalu render** starts by itself on that upload: narration (ElevenLabs, with a balance check first),
   animation, the spoken "follow for more stories" goodbye, checks, and a private pre-release under Releases.
   The id moves from `waiting.txt` to `done.txt`. You can also run it by hand with a story id.
