# అమ్మమ్మ కథలు • Ammamma Kathalu

Independent Telugu story renderer. Only manual runs are enabled. It creates a private Actions artifact with short.mp4 and meta.json for 14 days. Instagram posting is built in but stays off until you switch it on. There is no external repository checkout.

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

Run Actions → Ammamma Kathalu → Run workflow → fireflies → enable narration. The other stories are seed, crow, lion, axe, pigeons and tortoise, drawn by ChatGPT. With narration disabled the video contains music and captions only. Fireflies includes ten illustrated shots in two PNG sheets and needs no Cloudflare credentials. For stories without bundled artwork, either mode makes up to ten illustration requests plus transient retries unless you supply your own PNGs in ammamma/art/fireflies/01.png through 10.png or ammamma/art/seed/01.png through 10.png. Narration uses ten speech requests. Review before sharing.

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

1. **Ammamma Kathalu daily story** (Monday, Wednesday and Friday, 06:13 UTC): Claude writes the next tale from `ammamma/tales.yml` into
   `ammamma/stories/<id>.yaml` and the ten picture prompts into `ammamma/art/<id>/PROMPT.md`, and adds the id to
   `ammamma/waiting.txt`. Needs the secret `CLAUDE_CODE_OAUTH_TOKEN`.
2. **Pictures**: with the variable `AMMAMMA_SCHEDULE` set to `on`, your ChatGPT plan draws them through Codex as soon as
   the story is written: one character sheet, then ten scenes that follow it. Finished pictures are cached, so a rerun
   continues after a plan limit. You can instead upload `01.png` … `10.png` into `ammamma/art/<id>/` in ONE commit.
3. **Ammamma Kathalu render** starts by itself in both cases: narration (ElevenLabs, with a balance check first),
   animation, the spoken "follow for more stories" goodbye, checks, and a private pre-release under Releases.
   The id moves from `waiting.txt` to `done.txt`. You can also run it by hand with a story id.

## ChatGPT sign-in

Use a sign-in made only for this repository. Sharing one with Codex on your computer can sign either of them out. On your computer, with Codex and the GitHub CLI installed:

```sh
export CODEX_HOME="$HOME/.codex-ammamma"
mkdir -p "$CODEX_HOME" && echo 'cli_auth_credentials_store = "file"' > "$CODEX_HOME/config.toml"
codex login
gh secret set CODEX_AUTH_JSON --repo anilkumardvr/ammamma-kathalu < "$CODEX_HOME/auth.json" && rm "$CODEX_HOME/auth.json"
```

ChatGPT renews this sign-in from time to time, so the workflow saves the new copy after each run. That needs SECRETS_TOKEN: a fine-grained GitHub token limited to this repository with Secrets set to Read and write. Keep this repository private. If a run says the sign-in has expired, repeat the commands above.

## Sound and captions

ElevenLabs makes the voice with word timing (the spoken word lights up in gold), one theme for the whole channel (the
`music` text in ammamma/brand.yaml) and up to four sound effects per story (`sounds` in the story file). Music dips under
the voice and the mix is levelled for phones. Replies are cached, so reruns do not use credits again. If music or a
sound effect fails, the built-in score is used and the video is still made. The API key needs access to Text to Speech,
Sound Effects and Music.

## Switches and Instagram

| Name | Kind | Purpose |
|---|---|---|
| AMMAMMA_SCHEDULE | Variable | `on` draws and renders each daily story automatically |
| AMMAMMA_POST | Variable | `on` also posts those videos to Instagram |
| CODEX_AUTH_JSON, SECRETS_TOKEN | Secrets | ChatGPT sign-in, see above |
| INSTAGRAM_USER_ID | Variable | Numeric Instagram account ID from Meta |
| INSTAGRAM_TOKEN | Secret | Page access token with instagram_basic, instagram_content_publish and pages_read_engagement |

The Instagram account must be a professional account linked to a Facebook Page. To post one video you have approved, run
Actions → Post an approved video with its release name. A video is never posted twice.
