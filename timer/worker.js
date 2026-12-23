// Exact-time timer for Ammamma Kathalu (its own Cloudflare Worker, shared with no other channel).
// GitHub's own timer often starts hours late. This one tells GitHub "start now" at the right minute.
//
// Cron trigger to add (UTC):   23 9,14 * * *    09:23 = 2:53 pm India: write and make today's story
//                                               14:23 = 7:53 pm India: post it to Instagram
// Secret to add: GITHUB_TOKEN = a fine-grained GitHub key for this one repo, permission "Actions: Read and write".
const REPO = "anilkumardvr/ammamma-kathalu";

const JOBS = {
  9: { file: "ammamma-daily.yml", inputs: { source: "timer" } },
  14: { file: "ammamma-post.yml", inputs: {} },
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
    return new Response(r.ok ? "Timer: ready. GitHub accepts the key." : `Timer: GitHub refused the key (${r.status}).`);
  },
};
