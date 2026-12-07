"use client";

/* Pro and Cloud waitlist (homepage section #pricing). Signups go to the demo gate's /waitlist endpoint
   (deploy/cloudflare/demo-gate), which checks the visitor is human and stores them in Upstash; read them with
   scripts/waitlist.py. */
import { useEffect, useRef, useState } from "react";
import { ButtonLink, Eyebrow, Headline, Lede, Section } from "@/components/site/ui";
import { Reveal } from "@/components/site/motion";
import { DEMO_API, TURNSTILE_SITE_KEY } from "@/lib/demo";

type Plan = "pro" | "cloud";

const TEAM_SIZES: [string, string][] = [["just me", "Just me"], ["2-10", "2–10 people"], ["11-50", "11–50"], ["51-500", "51–500"], ["500+", "500+"]];
const PAY: [string, string][] = [["nothing", "Nothing, I'd only use it free"], ["under $20", "Under $20"], ["$20-100", "$20–100"],
    ["$100-500", "$100–500"], ["$500+", "$500 or more"], ["not sure", "Not sure yet"]];
const FRAMEWORKS: [string, string][] = [["claude-code-cursor", "Claude Code / Cursor (MCP)"], ["langchain", "LangChain / LangGraph"],
    ["vercel-ai", "Vercel AI SDK"], ["llama-index", "LlamaIndex"], ["crewai", "CrewAI"], ["n8n-dify", "n8n / Dify / Flowise"],
    ["own-code", "My own code (Python / TypeScript)"], ["other", "Something else"]];
const VOLUME: [string, string][] = [["under 100", "Under 100"], ["100-1k", "100–1,000"], ["1k-10k", "1,000–10,000"],
    ["10k-100k", "10,000–100,000"], ["100k+", "Over 100,000"], ["not sure", "Not sure yet"]];

const OPEN_SOURCE = [
    "No LLM calls to store or recall memories",
    "Says when it doesn't know instead of guessing",
    "Facts stay current when they change",
    "Receipts for every answer and verifiable deletion",
    "Python and TypeScript SDKs, MCP, and integrations for LangChain, LlamaIndex, Haystack, CrewAI, Pydantic AI, Microsoft Agent Framework, Google ADK, Vercel AI SDK, n8n, Dify, Langflow, Flowise, Open WebUI, LibreChat and Hermes Agent",
];
const PRO = [
    "Everything in the self-hosted version, on your own servers",
    "One memory shared by your team's agents and people",
    "Roles and scopes: what each agent, team or project may read, write and correct",
    "Audit log: who wrote, read and corrected each memory",
    "A console to review and correct what your agents learned",
    "Single sign-on",
    "Mattermost and Slack apps (installed as your own internal app)",
    "Priority support",
];
const CLOUD = [
    "The same memory engine, run for you: no servers to manage",
    "No LLM calls, so usage costs stay low",
    "Backups and updates handled for you",
    "A choice of data region",
    "Pay for what you use",
];

function loadTurnstile(): Promise<void> {
    if (window.turnstile) return Promise.resolve();
    return new Promise((resolve, reject) => {
        const existing = document.querySelector<HTMLScriptElement>("script[data-turnstile]");
        const tag = existing || document.createElement("script");
        if (!existing) {
            tag.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
            tag.async = true;
            tag.dataset.turnstile = "1";
            document.head.appendChild(tag);
        }
        tag.addEventListener("load", () => resolve());
        tag.addEventListener("error", () => reject(new Error("The human check could not load. Is a content blocker on?")));
    });
}

function WaitlistForm({ plan }: { plan: Plan }) {
    const [email, setEmail] = useState("");
    const [team, setTeam] = useState("");
    const [pay, setPay] = useState("");
    const [framework, setFramework] = useState("");
    const [volume, setVolume] = useState("");
    const [useCase, setUseCase] = useState("");
    const [token, setToken] = useState("");
    const [state, setState] = useState<"idle" | "sending" | "done" | "error">("idle");
    const [message, setMessage] = useState("");
    const box = useRef<HTMLDivElement>(null);
    const widget = useRef<string | null>(null);

    useEffect(() => {
        let cancelled = false;
        loadTurnstile().then(() => {
            if (cancelled || !box.current || !window.turnstile) return;
            widget.current = window.turnstile.render(box.current, {
                sitekey: TURNSTILE_SITE_KEY,
                appearance: "interaction-only",  // invisible unless a click is needed
                callback: (t: string) => { if (!cancelled) setToken(t); },
                "expired-callback": () => { if (!cancelled) setToken(""); },
                "error-callback": () => { if (!cancelled) { setState("error"); setMessage("The human check could not load. Please reload the page."); } },
            });
        }).catch((e) => { if (!cancelled) { setState("error"); setMessage((e as Error).message); } });
        return () => {
            cancelled = true;
            if (widget.current && window.turnstile) { try { window.turnstile.remove(widget.current); } catch { /* already gone */ } }
        };
    }, []);

    async function submit(e: React.FormEvent) {
        e.preventDefault();
        if (!token) { setState("error"); setMessage("One moment: the human check is still running."); return; }
        setState("sending");
        try {
            const r = await fetch(`${DEMO_API}/waitlist`, {
                method: "POST", headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ turnstile: token, plan, email, team_size: team || null, pay_monthly: pay || null,
                                       framework: framework || null, messages_per_day: volume || null, use_case: useCase }),
            });
            const body = await r.json().catch(() => ({}));
            if (!r.ok) throw new Error(body.detail || "Something went wrong. Please try again.");
            setState("done");
            setMessage(body.updated ? "Thanks, your answers are updated." : "Thanks, you're on the list. We'll write when it's ready.");
        } catch (err) {
            setState("error");
            setMessage((err as Error).message);
            setToken("");
            if (widget.current && window.turnstile) window.turnstile.reset(widget.current);  // a check is single-use
        }
    }

    if (state === "done") return <p className="mt-6 rounded-2xl bg-good/10 p-4 text-[15px] text-good">{message}</p>;
    const field = "mt-1 w-full rounded-xl border border-line bg-card px-3 py-2 text-[15px] text-ink";
    return (
        <form onSubmit={submit} className="mt-6 space-y-3 text-[14px]">
            <label className="block">
                <span className="text-ink-2">Work email</span>
                <input type="email" required maxLength={254} value={email} onChange={(e) => setEmail(e.target.value)} className={field} />
            </label>
            <label className="block">
                <span className="text-ink-2">Team size</span>
                <select value={team} onChange={(e) => setTeam(e.target.value)} className={field}>
                    <option value="">Choose…</option>
                    {TEAM_SIZES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                </select>
            </label>
            <label className="block">
                <span className="text-ink-2">What would you expect to pay per month?</span>
                <select value={pay} onChange={(e) => setPay(e.target.value)} className={field}>
                    <option value="">Choose…</option>
                    {PAY.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                </select>
            </label>
            <label className="block">
                <span className="text-ink-2">Which framework or tool would you use it with?</span>
                <select value={framework} onChange={(e) => setFramework(e.target.value)} className={field}>
                    <option value="">Choose…</option>
                    {FRAMEWORKS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                </select>
            </label>
            <label className="block">
                <span className="text-ink-2">About how many messages a day would it remember?</span>
                <select value={volume} onChange={(e) => setVolume(e.target.value)} className={field}>
                    <option value="">Choose…</option>
                    {VOLUME.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                </select>
            </label>
            <label className="block">
                <span className="text-ink-2">What would you use it for? (optional)</span>
                <textarea maxLength={500} rows={2} value={useCase} onChange={(e) => setUseCase(e.target.value)} className={field} />
            </label>
            <div ref={box} />
            <button type="submit" disabled={state === "sending"} data-track="waitlist_submit" data-track-label={plan}
                className="inline-flex h-10 items-center rounded-full px-5 text-[15px] font-medium bg-cta text-cta-ink hover:bg-cta-hover transition-colors disabled:opacity-60">
                {state === "sending" ? "Joining…" : `Join the ${plan === "pro" ? "Pro" : "Cloud"} waitlist`}
            </button>
            {state === "error" && <p className="text-warn">{message}</p>}
            <p className="text-[12px] leading-snug text-ink-3">
                We keep your email and answers only to tell you when it&rsquo;s ready and to ask about your needs. To be removed, write to hello@recallic.com.
            </p>
        </form>
    );
}

function Card({ title, tag, sub, features, children, highlight = false }:
    { title: string; tag: string; sub: string; features: string[]; children: React.ReactNode; highlight?: boolean }) {
    return (
        <div className={`apple-card rounded-[28px] p-7 md:p-8 card-edge text-ink flex flex-col ${highlight ? "ring-2 ring-accent" : ""}`}>
            <p className="type-eyebrow text-accent">{tag}</p>
            <h3 className="mt-2 text-[26px] font-semibold">{title}</h3>
            <p className="mt-2 text-[15px] text-ink-2">{sub}</p>
            <ul className="mt-5 space-y-2 text-[15px]">
                {features.map((f) => <li key={f} className="flex gap-2"><span aria-hidden="true" className="text-accent">✓</span><span>{f}</span></li>)}
            </ul>
            <div className="mt-auto">{children}</div>
        </div>
    );
}

export function PricingSection() {
    return (
        <Section id="pricing">
            <Reveal>
                <Eyebrow>Pro and Cloud</Eyebrow>
                <Headline className="max-w-[820px]">Free to self-host. Pro and Cloud are on the way.</Headline>
                <Lede className="mt-5">
                    The self-hosted version is available now. Pro (for teams, on your own servers) and Cloud (hosted by us) are
                    planned. Join the waitlist and tell us what you&rsquo;d pay; we&rsquo;ll write to you when they&rsquo;re ready.
                </Lede>
            </Reveal>
            <div className="mt-12 grid gap-6 md:grid-cols-3">
                <Card title="Self-hosted" tag="Available now" sub="Free. Your servers, your data." features={OPEN_SOURCE}>
                    <div className="mt-6"><ButtonLink href="/sdk">Get started</ButtonLink></div>
                </Card>
                <Card title="Pro" tag="Planned · waitlist" sub="Shared, governed memory for teams of agents and people." features={PRO} highlight>
                    <WaitlistForm plan="pro" />
                </Card>
                <Card title="Cloud" tag="Planned · waitlist" sub="Recallic, hosted for you." features={CLOUD}>
                    <WaitlistForm plan="cloud" />
                </Card>
            </div>
            <p className="mt-8 text-[13px] text-ink-3 max-w-[760px]">
                The self-hosted server is source available under the Functional Source License: free to self-host and to use in your
                own products, including commercially; the only restriction is offering it as a competing service. Each release becomes
                Apache 2.0 after two years. The SDKs and integrations are Apache 2.0.
            </p>
        </Section>
    );
}
