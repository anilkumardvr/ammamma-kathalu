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
| YOUTUBE_SIGNIN | Secret | YouTube: set by the connect command (the owner's own Google app "Telugu Channels Uploader") |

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

## Daily stories

Everything runs by itself, two stories a day (8:00 am and 6:30 pm India time):

1. **Story** (12:57 am and 1:27 am India: both videos of the day are ready by about 2 am): Claude writes the next tale from
   `ammamma/tales.yml`. A long tale becomes 2 to 4 parts, shown one after the other. A check rejects repeats.
2. **Render**: ChatGPT draws the pictures and the thumbnail, Ammamma narrates, and the video is made and saved as a
   private pre-release. You get a GitHub notice with the link. **Close that notice before the posting time to stop the post.**
3. **Post** (8:00 am and 6:30 pm India): the video and its thumbnail go to Instagram, one each time, and the notice
   gets the Instagram link. Problems are reported the same way.

`ammamma/waiting.txt` lists stories still to be made, `ammamma/done.txt` the finished ones. You can also upload your own
pictures as `01.png` … `10.png` and `cover.png` into `ammamma/art/<id>/`. To check a video with Instagram without
posting it, run Post an approved video with "Only let Instagram check".

## Animated clips
- ChatGPT draws all pictures of every story, the opening and the ending too. Only Ammamma's opening
  (`ammamma/talking/opening.mp4`, made once with ElevenLabs lip-sync) is the same clip in every story; `talking:` in `ammamma/brand.yaml` switches it.
- **Flow clip:** right after each post, the next story is written and drawn (`ammamma-tomorrow.yml`). You get a
  notice with a page (release `flow-<story id>`) that has the best picture and a prompt for https://flow.google.com. Drop
  your clip on that page. No clip: the video uses the picture. Flow has no official free automation, so this step is by hand.
- `ammamma/clips/<story id>/04.mp4` replaces the picture of shot 4 in that one story (any shot from 01 to 10).
- Vertical MP4, any length: a long clip is cut, a short one is slowed a little and its last frame held. Its sound is not used.

## ChatGPT sign-in

Use a sign-in made only for this repository. Sharing one with Codex on your computer can sign either of them out. On your computer, with Codex and the GitHub CLI installed:

```sh
export CODEX_HOME="$HOME/.codex-ammamma"
mkdir -p "$CODEX_HOME" && echo 'cli_auth_credentials_store = "file"' > "$CODEX_HOME/config.toml"
codex login
gh secret set CODEX_AUTH_JSON --repo anilkumardvr/ammamma-kathalu < "$CODEX_HOME/auth.json" && rm "$CODEX_HOME/auth.json"
```

ChatGPT renews this sign-in from time to time, so the workflow saves the new copy after each run. This repository is public, so the sign-in lives only in the private repository ammamma-kathalu-studio, which draws the pictures (studio/draw.yml, ammamma/studio.py). Both repositories have the secret SECRETS_TOKEN: a fine-grained GitHub token limited to these two, with Actions, Contents, Secrets and Workflows set to Read and write. Never make the studio public. If a run says the sign-in has expired, repeat the commands above.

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
| AMMAMMA_POST | Variable | `on` posts them to Instagram at 8:00 am and 6:30 pm India time |
| CODEX_AUTH_JSON, SECRETS_TOKEN | Secrets | ChatGPT sign-in, see above |
| INSTAGRAM_TOKEN | Secret | Non-expiring token of the Meta system user "Ammamma Poster" with instagram_basic, instagram_content_publish, pages_read_engagement, pages_show_list and business_management |

The Instagram account must be a professional account linked to a Facebook Page. To post one video you have approved, run
Actions → Post an approved video with its release name. A video is never posted twice.
