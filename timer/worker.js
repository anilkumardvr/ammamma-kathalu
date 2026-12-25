// Exact-time timer for Ammamma Kathalu (its own Cloudflare Worker, shared with no other channel).
// GitHub's own timer often starts hours late. This one tells GitHub "start now" at the right minute.
//
// Two stories a day. The two cron triggers (UTC). Only two, because Cloudflare's free plan allows five in the whole account:
//   27 1 * * *           6:57 am India: post (live at about 7:00 am)
//   57 9,11,14 * * *     3:27 pm India: make the video for the 5:30 pm post
//                        5:27 pm India: post (live at about 5:30 pm)
//                        8:27 pm India: make the video for the 7:00 am post
// Secret to add: GITHUB_TOKEN = a fine-grained GitHub key for this one repo, permission "Actions: Read and write".
const REPO = "anilkumardvr/ammamma-kathalu";

const JOBS = {
  1: { file: "ammamma-post.yml", inputs: {} },
  9: { file: "ammamma-daily.yml", inputs: { source: "timer" } },
  11: { file: "ammamma-post.yml", inputs: {} },
  14: { file: "ammamma-daily.yml", inputs: { source: "timer" } },
};

const github = (env, path, options = {}) => fetch(`https://api.github.com/repos/${REPO}/${path}`, {
  ...options,
  headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json", "User-Agent": "ammamma-timer" },
});

async function start(env, job, wait) {
  let last = "";
  for (let attempt = 0; attempt < 3; attempt++) {
    if (attempt) await wait(20000);
    const r = await github(env, `actions/workflows/${job.file}/dispatches`, { method: "POST", body: JSON.stringify({ ref: "main", inputs: job.inputs }) });
    if (r.ok) return console.log(`started ${job.file}`);
    last = `GitHub answered ${r.status}`;
    if (r.status < 500 && r.status !== 429) break;
  }
  throw new Error(`${job.file} not started: ${last}`);
}

export default {
  async scheduled(controller, env) {
    const job = JOBS[new Date(controller.scheduledTime).getUTCHours()];
    if (!job) throw new Error("no job for this hour");
    await start(env, job, (ms) => new Promise((ok) => setTimeout(ok, ms)));
  },
  // Opening the Worker's address only checks the setup. It never starts anything.
  async fetch(request, env) {
    if (new URL(request.url).pathname !== "/") return new Response("Not found", { status: 404 });
    if (!env.GITHUB_TOKEN) return new Response("Timer: the GITHUB_TOKEN secret is missing.");
    const r = await github(env, "actions/workflows/ammamma-post.yml");
    return new Response(r.ok ? "Timer: ready. Two stories a day." : `Timer: GitHub refused the key (${r.status}).`);
  },
};
