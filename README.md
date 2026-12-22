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
| CLOUDFLARE_ACCOUNT_ID | Variable | Workers AI account |
| CLOUDFLARE_API_TOKEN | Secret | Workers AI access for illustrations |
| AMMAMMA_VOICE_ID | Variable | Choose a Telugu storyteller voice |
| ELEVENLABS_API_KEY | Secret | Speech generation |

Keep keys out of source control, logs and chat. For independently billed usage use separate service accounts or quotas. A separate GitHub project alone does not isolate usage limits on the same provider account.

Run Actions → Ammamma Kathalu → Run workflow → fireflies → enable narration. The other stories are listed in ammamma/queue.yaml. With narration disabled the video contains music and captions only. Fireflies includes ten illustrated shots in two PNG sheets and needs no Cloudflare credentials. For stories without bundled artwork, either mode makes up to ten illustration requests plus transient retries unless you supply your own PNGs in ammamma/art/fireflies/01.png through 10.png or ammamma/art/seed/01.png through 10.png. Narration uses ten speech requests. Review before sharing.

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
