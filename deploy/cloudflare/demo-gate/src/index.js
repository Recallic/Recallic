/**
 * The gate in front of the public demo (https://www.recallic.com/demo): demo-api.recallic.com.
 *
 *   POST /session  { turnstile }        -> { token }   one human check (Cloudflare Turnstile) per visit
 *   GET  /health                         (token)      wakes the demo server
 *   POST /store    { content }           (token)      at most 5 messages per visitor per day
 *   POST /recall   { query }             (token)
 *   POST /waitlist { turnstile, plan, email, team_size, pay_monthly, framework, messages_per_day, use_case }   Pro / Cloud waitlist (no token)
 *   POST /spaces-access { turnstile, name, email, company, team_size, agents, message }   Spaces early access (no token)
 *
 * Every limit lives in Upstash Redis, so it survives the demo server sleeping or being redeployed:
 *   messages:  5 per session and 5 per IP per day          requests: 20 per IP per minute
 *   all visitors together: DAILY_REQUESTS per UTC day        sessions: 20 per IP per day
 * Requests reach the demo server (Modal) only from here, with a secret it checks (GATE_SECRET) and the
 * visitor's real IP; the demo server refuses everything else.
 *
 * Secrets (wrangler secret put): TURNSTILE_SECRET, UPSTASH_URL, UPSTASH_TOKEN, GATE_SECRET, SESSION_SECRET,
 * BREVO_API_KEY (Spaces early-access emails; MAIL_FROM must be a sender verified in Brevo).
 */

const ORIGINS = ["https://www.recallic.com", "https://recallic.com", "https://spaces.recallic.com"];
const MESSAGES_PER_DAY = 5;
const REQUESTS_PER_MINUTE = 20;
const SESSIONS_PER_IP_PER_DAY = 20;
const DAILY_REQUESTS = 3000;
const SESSION_HOURS = 24;
const WAITLIST_PER_IP_PER_DAY = 10;
const PLANS = ["pro", "cloud"];
const TEAM_SIZES = ["just me", "2-10", "11-50", "51-500", "500+"];
const PAY_OPTIONS = ["nothing", "under $20", "$20-100", "$100-500", "$500+", "not sure"];
const FRAMEWORKS = ["claude-code-cursor", "langchain", "vercel-ai", "llama-index", "crewai", "n8n-dify", "own-code", "other"];
const VOLUMES = ["under 100", "100-1k", "1k-10k", "10k-100k", "100k+", "not sure"];
const ACCESS_PER_IP_PER_DAY = 5;
const SPACES_TEAM = ["1-10", "11-50", "51-200", "200+"];
const SPACES_AGENTS = ["none yet", "1-5", "6-20", "20+"];

const enc = new TextEncoder();

function cors(origin) {
    const allowed = ORIGINS.includes(origin) || /^http:\/\/localhost:\d+$/.test(origin || "");
    return allowed ? { "Access-Control-Allow-Origin": origin, "Vary": "Origin",
                       "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                       "Access-Control-Allow-Headers": "Content-Type, Authorization", "Access-Control-Max-Age": "86400" } : {};
}

function reply(status, body, origin) {
    return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", ...cors(origin) } });
}

const b64url = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

async function hmac(secret, text) {
    const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
    return b64url(await crypto.subtle.sign("HMAC", key, enc.encode(text)));
}

function sameString(a, b) {  // constant time
    if (a.length !== b.length) return false;
    let d = 0;
    for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
    return d === 0;
}

async function newToken(env) {
    const sid = b64url(crypto.getRandomValues(new Uint8Array(16)));
    const exp = Math.floor(Date.now() / 1000) + SESSION_HOURS * 3600;
    return `${sid}.${exp}.${await hmac(env.SESSION_SECRET, `${sid}.${exp}`)}`;
}

async function sessionOf(request, env) {
    const token = (request.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
    const [sid, exp, sig] = token.split(".");
    if (!sid || !exp || !sig || Number(exp) < Date.now() / 1000) return null;
    return sameString(sig, await hmac(env.SESSION_SECRET, `${sid}.${exp}`)) ? sid : null;
}

/** Runs Redis commands in one round trip; returns their results. */
async function redis(env, commands) {
    const r = await fetch(`${env.UPSTASH_URL}/pipeline`, {
        method: "POST", headers: { Authorization: `Bearer ${env.UPSTASH_TOKEN}` }, body: JSON.stringify(commands) });
    if (!r.ok) throw new Error(`limits store ${r.status}`);
    return (await r.json()).map((x) => x.result);
}

/** Counts this request against the per-minute and daily limits; returns an error message or null. */
async function countRequest(env, ip) {
    const minute = Math.floor(Date.now() / 60000), day = new Date().toISOString().slice(0, 10);
    const [perMinute, , all] = await redis(env, [
        ["INCR", `rl:m:${ip}:${minute}`], ["EXPIRE", `rl:m:${ip}:${minute}`, "120"],
        ["INCR", `rl:day:${day}`], ["EXPIRE", `rl:day:${day}`, "172800"]]);
    if (all > DAILY_REQUESTS) return "The demo has had a busy day. Please come back tomorrow.";
    if (perMinute > REQUESTS_PER_MINUTE) return "Too many requests from you in a minute; try again shortly.";
    return null;
}

/**
 * Permanent usage totals, one Redis hash per UTC day (stats:YYYY-MM-DD): sessions (passed the human check), chatted
 * (sessions that stored a first message), messages, questions. Unique visitors are a HyperLogLog of a salted hash of
 * the IP (an estimate; the IPs cannot be read back). No message text and no IP is stored. Written after the reply is
 * sent and failures are ignored, so counting never slows or breaks the demo. Read with scripts/demo_stats.py.
 */
function track(ctx, env, ip, fields) {
    const day = new Date().toISOString().slice(0, 10);
    const work = (async () => {
        const cmds = Object.entries(fields).map(([f, n]) => ["HINCRBY", `stats:${day}`, f, String(n)]);
        if (fields.sessions) cmds.push(["PFADD", `stats:visitors:${day}`, await hmac(env.SESSION_SECRET, `visitor:${day}:${ip}`)]);
        await redis(env, cmds);
    })().catch(() => {});
    if (ctx && ctx.waitUntil) ctx.waitUntil(work);
}

async function human(env, turnstile, ip) {
    const form = new FormData();
    form.append("secret", env.TURNSTILE_SECRET); form.append("response", turnstile); form.append("remoteip", ip);
    return (await (await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: form })).json()).success;
}

/**
 * Pro / Cloud waitlist (https://www.recallic.com/#pricing). One entry per plan and email, kept in the Redis hash
 * "waitlist" (field "<plan>:<email>", value JSON: plan, email, team size, what they would pay per month, use case,
 * country from Cloudflare, first and last signup time). No IP is stored. Signing up again updates the answers.
 * Read with scripts/waitlist.py; an entry is deleted with `python3 scripts/waitlist.py --delete <email>`.
 */
async function waitlist(request, env, ip, origin) {
    const b = await request.json().catch(() => ({}));
    if (!b.turnstile || typeof b.turnstile !== "string") return reply(400, { detail: "Missing the human check." }, origin);
    const plan = String(b.plan || "").toLowerCase(), email = String(b.email || "").trim().toLowerCase();
    if (!PLANS.includes(plan)) return reply(422, { detail: "Unknown plan." }, origin);
    if (email.length > 254 || !/^[^\s@]+@[^\s@]+\.[a-z]{2,}$/.test(email)) return reply(422, { detail: "Please enter a valid email address." }, origin);
    const team = TEAM_SIZES.includes(b.team_size) ? b.team_size : null;
    const pay = PAY_OPTIONS.includes(b.pay_monthly) ? b.pay_monthly : null;
    const framework = FRAMEWORKS.includes(b.framework) ? b.framework : null;
    const volume = VOLUMES.includes(b.messages_per_day) ? b.messages_per_day : null;
    const useCase = typeof b.use_case === "string" ? b.use_case.trim().slice(0, 500) : "";
    if (!(await human(env, b.turnstile, ip))) return reply(403, { detail: "The human check did not pass. Please reload the page." }, origin);
    const day = new Date().toISOString().slice(0, 10);
    const [n] = await redis(env, [["INCR", `rl:wl:${ip}:${day}`], ["EXPIRE", `rl:wl:${ip}:${day}`, "172800"]]);
    if (n > WAITLIST_PER_IP_PER_DAY) return reply(429, { detail: "Too many signups from you today; please try again tomorrow." }, origin);
    const field = `${plan}:${email}`, now = new Date().toISOString();
    const [old] = await redis(env, [["HGET", "waitlist", field]]);
    let first = now;
    try { first = old ? JSON.parse(old).first_signup || now : now; } catch { /* keep now */ }
    const entry = { plan, email, team_size: team, pay_monthly: pay, framework, messages_per_day: volume, use_case: useCase,
                    country: request.headers.get("CF-IPCountry") || null, first_signup: first, last_signup: now };
    await redis(env, [["HSET", "waitlist", field, JSON.stringify(entry)]]);
    return reply(200, { ok: true, updated: Boolean(old) }, origin);
}

/** One line of user text: no control characters, trimmed, at most n characters. */
const line = (v, n) => (typeof v === "string" ? v.replace(/[\u0000-\u001f\u007f]+/g, " ").trim().slice(0, n) : "");

/**
 * Recallic Spaces early access (the Spaces site's form). Each request is kept in the Redis hash "spaces_access"
 * (field: email; value JSON with the answers, country from Cloudflare, first and last time; no IP), then emailed to
 * MAIL_TO through Brevo with the visitor as reply-to, so answering the email answers them. The entry is saved first,
 * so a failed email loses nothing; "emailed" records whether the email went.
 */
async function spacesAccess(request, env, ip, origin) {
    const b = await request.json().catch(() => ({}));
    if (!b.turnstile || typeof b.turnstile !== "string") return reply(400, { detail: "Missing the human check." }, origin);
    const email = line(b.email, 254).toLowerCase();
    if (!/^[^\s@]+@[^\s@]+\.[a-z]{2,}$/.test(email)) return reply(422, { detail: "Please enter a valid email address." }, origin);
    const name = line(b.name, 120);
    if (!name) return reply(422, { detail: "Please tell us your name." }, origin);
    const company = line(b.company, 160);
    const team = SPACES_TEAM.includes(b.team_size) ? b.team_size : null;
    const agents = SPACES_AGENTS.includes(b.agents) ? b.agents : null;
    const message = typeof b.message === "string" ? b.message.replace(/\r/g, "").trim().slice(0, 1500) : "";
    if (!(await human(env, b.turnstile, ip))) return reply(403, { detail: "The human check did not pass. Please reload the page." }, origin);
    const day = new Date().toISOString().slice(0, 10);
    const [n] = await redis(env, [["INCR", `rl:sa:${ip}:${day}`], ["EXPIRE", `rl:sa:${ip}:${day}`, "172800"]]);
    if (n > ACCESS_PER_IP_PER_DAY) return reply(429, { detail: "Too many requests from you today; please try again tomorrow." }, origin);

    const now = new Date().toISOString(), country = request.headers.get("CF-IPCountry") || null;
    const [old] = await redis(env, [["HGET", "spaces_access", email]]);
    let first = now;
    try { first = old ? JSON.parse(old).first || now : now; } catch { /* keep now */ }
    const entry = { name, email, company, team_size: team, agents, message, country, first, last: now, emailed: false };
    await redis(env, [["HSET", "spaces_access", email, JSON.stringify(entry)]]);

    const text = [`Name: ${name}`, `Email: ${email}`, `Company: ${company || "-"}`, `Team size: ${team || "-"}`,
        `AI agents: ${agents || "-"}`, `Country: ${country || "-"}`, "", "What their people and agents work on:", message || "-",
        "", ...(old ? ["(They had asked before; this updates their answers.)"] : []), "Reply to this email to answer them."].join("\n");
    try {
        const r = await fetch("https://api.brevo.com/v3/smtp/email", {
            method: "POST", headers: { "api-key": env.BREVO_API_KEY, "Content-Type": "application/json", Accept: "application/json" },
            body: JSON.stringify({
                sender: { name: "Recallic Spaces site", email: env.MAIL_FROM }, to: [{ email: env.MAIL_TO }],
                replyTo: { email, name }, subject: `Spaces early access: ${company || name}`.slice(0, 150), textContent: text }) });
        if (r.ok) { entry.emailed = true; await redis(env, [["HSET", "spaces_access", email, JSON.stringify(entry)]]); }
    } catch { /* kept in Redis; emailed stays false */ }
    return reply(200, { ok: true, updated: Boolean(old) }, origin);
}

async function forward(env, path, init, ip) {
    const headers = { "Content-Type": "application/json", "X-Demo-Gate": env.GATE_SECRET, "X-Demo-Client": ip };
    const r = await fetch(`${env.DEMO_ORIGIN}${path}`, { ...init, headers });
    return { status: r.status, body: await r.json().catch(() => ({ detail: "The demo server answered oddly." })) };
}

export default {
    async fetch(request, env, ctx) {
        const url = new URL(request.url), origin = request.headers.get("Origin") || "";
        if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors(origin) });
        const ip = request.headers.get("CF-Connecting-IP") || "unknown";
        try {
            if (url.pathname === "/waitlist" && request.method === "POST") return await waitlist(request, env, ip, origin);
            if (url.pathname === "/spaces-access" && request.method === "POST") return await spacesAccess(request, env, ip, origin);
            if (url.pathname === "/session" && request.method === "POST") {
                const { turnstile } = await request.json().catch(() => ({}));
                if (!turnstile || typeof turnstile !== "string") return reply(400, { detail: "Missing the human check." }, origin);
                if (!(await human(env, turnstile, ip))) return reply(403, { detail: "The human check did not pass. Please reload the page." }, origin);
                const day = new Date().toISOString().slice(0, 10);
                const [sessions] = await redis(env, [["INCR", `rl:s:${ip}:${day}`], ["EXPIRE", `rl:s:${ip}:${day}`, "172800"]]);
                if (sessions > SESSIONS_PER_IP_PER_DAY) return reply(429, { detail: "Too many new visits from you today; come back tomorrow." }, origin);
                track(ctx, env, ip, { sessions: 1 });
                return reply(200, { token: await newToken(env) }, origin);
            }

            const sid = await sessionOf(request, env);
            if (!sid) return reply(401, { detail: "Your demo session expired. Please reload the page." }, origin);
            const limited = await countRequest(env, ip);
            if (limited) return reply(429, { detail: limited }, origin);

            if (url.pathname === "/health" && request.method === "GET") {
                const r = await forward(env, "/health", { method: "GET" }, ip);
                return reply(r.status, r.body, origin);
            }
            if (url.pathname === "/store" && request.method === "POST") {
                const { content } = await request.json().catch(() => ({}));
                if (typeof content !== "string" || !content.trim() || content.length > 400)
                    return reply(422, { detail: "A message is 1 to 400 characters." }, origin);
                const day = new Date().toISOString().slice(0, 10);
                const [bySession, , byIp] = await redis(env, [
                    ["INCR", `rl:msg:s:${sid}`], ["EXPIRE", `rl:msg:s:${sid}`, "172800"],
                    ["INCR", `rl:msg:ip:${ip}:${day}`], ["EXPIRE", `rl:msg:ip:${ip}:${day}`, "172800"]]);
                if (bySession > MESSAGES_PER_DAY || byIp > MESSAGES_PER_DAY)
                    return reply(429, { detail: `The demo keeps ${MESSAGES_PER_DAY} messages per visitor. Ask about them, or come back tomorrow for a fresh start.` }, origin);
                const r = await forward(env, "/store", { method: "POST", body: JSON.stringify({ session: sid, content }) }, ip);
                if (r.status < 300) track(ctx, env, ip, bySession === 1 ? { messages: 1, chatted: 1 } : { messages: 1 });
                return reply(r.status, r.body, origin);
            }
            if (url.pathname === "/recall" && request.method === "POST") {
                const { query } = await request.json().catch(() => ({}));
                if (typeof query !== "string" || !query.trim() || query.length > 400)
                    return reply(422, { detail: "A question is 1 to 400 characters." }, origin);
                const r = await forward(env, "/recall", { method: "POST", body: JSON.stringify({ session: sid, query }) }, ip);
                if (r.status < 300) track(ctx, env, ip, { questions: 1 });
                return reply(r.status, r.body, origin);
            }
            return reply(404, { detail: "Not found." }, origin);
        } catch (e) {
            return reply(503, { detail: "The demo is unavailable right now. Please try again in a minute." }, origin);
        }
    },
};
