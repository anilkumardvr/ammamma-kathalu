# అమ్మమ్మ కథలు • Ammamma Kathalu

Independent Telugu story renderer. It creates a private Actions artifact with short.mp4 and meta.json for 14 days. Scheduling and Instagram posting are built in but stay off until you switch them on (see Automation).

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
| CODEX_AUTH_JSON | Secret | ChatGPT sign-in used for illustrations |
| SECRETS_TOKEN | Secret | GitHub token that saves the refreshed ChatGPT sign-in |
| AMMAMMA_VOICE_ID | Variable | Choose a Telugu storyteller voice |
| ELEVENLABS_API_KEY | Secret | Speech generation |

Keep keys out of source control, logs and chat. For independently billed usage use separate service accounts or quotas. A separate GitHub project alone does not isolate usage limits on the same provider account.

Run Actions → Ammamma Kathalu → Run workflow → fireflies → enable narration. The other stories are listed in ammamma/queue.yaml. With narration disabled the video contains music and captions only. Fireflies includes ten illustrated shots in two PNG sheets and needs no Cloudflare credentials. For other stories ChatGPT draws one character sheet and ten scenes through Codex, within the plan's Codex usage limits. Finished pictures are cached, so a rerun after a limit continues where it stopped. You can also supply your own pictures as ammamma/art/STORY/01.png through 10.png. Narration uses ten speech requests. Review before sharing.

## ChatGPT sign-in

Use a sign-in made only for this repository. Sharing one with Codex on your computer can sign either of them out. On your computer, with Codex and the GitHub CLI installed:

```sh
export CODEX_HOME="$HOME/.codex-ammamma"
mkdir -p "$CODEX_HOME" && echo 'cli_auth_credentials_store = "file"' > "$CODEX_HOME/config.toml"
codex login
gh secret set CODEX_AUTH_JSON --repo anilkumardvr/ammamma-kathalu < "$CODEX_HOME/auth.json" && rm "$CODEX_HOME/auth.json"
```

ChatGPT renews this sign-in from time to time, so the workflow saves the new copy after each run. That needs SECRETS_TOKEN: a fine-grained GitHub token limited to this repository with Secrets set to Read and write. Keep this repository private. If a run says the sign-in has expired, repeat the commands above.

To use Cloudflare Workers AI pictures instead, set the variable AMMAMMA_ART to `cloudflare` and add CLOUDFLARE_ACCOUNT_ID (variable) and CLOUDFLARE_API_TOKEN (secret).

## Automation

Runs on Monday, Wednesday and Friday at 18:37 India time take the next story in ammamma/queue.yaml, make the video, save it as a private release and post it to Instagram. Two repository variables control this. Both are off until set to `on`.

| Name | Kind | Purpose |
|---|---|---|
| AMMAMMA_SCHEDULE | Variable | `on` makes videos on the schedule |
| AMMAMMA_POST | Variable | `on` also posts scheduled videos to Instagram |
| INSTAGRAM_USER_ID | Variable | Numeric Instagram account ID from Meta |
| INSTAGRAM_TOKEN | Secret | Page access token with instagram_basic, instagram_content_publish and pages_read_engagement |

The Instagram account must be a professional account linked to a Facebook Page. With only the schedule on, videos wait in Releases for review. To post one you have approved, run Actions → Post an approved video with its release name. A video is never posted twice. An empty queue fails the run so that GitHub notifies you.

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
