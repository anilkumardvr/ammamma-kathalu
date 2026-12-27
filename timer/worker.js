// Exact-time timer for Ammamma Kathalu (its own Cloudflare Worker, shared with no other channel).
// GitHub's own timer often starts hours late. This one tells GitHub "start now" at the right minute.
//
// Two stories a day. One cron trigger (UTC), because Cloudflare's free plan allows only five in the whole account:
//   27,57 2,11,12,19 * * *   it wakes eight times a day and does something at the times in JOBS
// Secret to add: GITHUB_TOKEN = a fine-grained GitHub key for this one repo, permission "Actions: Read and write".
const REPO = "anilkumardvr/ammamma-kathalu";

const JOBS = [
  { at: "02:27", file: "ammamma-post.yml" },                                   // 7:57 am India: post (live at about 8:00 am)
  { at: "02:57", file: "weekend.yml", day: 0 },                                // Sunday 8:27 am: the big story is live, its first part goes to Instagram
  { at: "11:57", file: "weekend.yml", day: 6 },                                // Saturday 5:27 pm: the same for the Saturday story
  { at: "12:57", file: "ammamma-post.yml" },                                   // 6:27 pm India: post (live at about 6:30 pm)
  { at: "19:27", file: "ammamma-daily.yml", inputs: { source: "timer" } },     // 12:57 am India: make the first video
  { at: "19:57", file: "ammamma-daily.yml", inputs: { source: "timer" } },     // 1:27 am India: make the second. Both ready by about 2 am
];

const github = (env, path, options = {}) => fetch(`https://api.github.com/repos/${REPO}/${path}`, {
  ...options,
  headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json", "User-Agent": "ammamma-timer" },
});

async function start(env, job, wait) {
  let last = "";
  for (let attempt = 0; attempt < 3; attempt++) {
    if (attempt) await wait(20000);
    const r = await github(env, `actions/workflows/${job.file}/dispatches`, { method: "POST", body: JSON.stringify({ ref: "main", inputs: job.inputs || {} }) });
    if (r.ok) return console.log(`started ${job.file}`);
    last = `GitHub answered ${r.status}`;
    if (r.status < 500 && r.status !== 429) break;
  }
  throw new Error(`${job.file} not started: ${last}`);
}

export default {
  async scheduled(controller, env) {
    const now = new Date(controller.scheduledTime);
    const job = JOBS.find((j) => j.at === now.toISOString().slice(11, 16) && (j.day === undefined || j.day === now.getUTCDay()));
    if (!job) return;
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
