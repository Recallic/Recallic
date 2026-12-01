"use client";

import { Nav } from "@/components/site/Nav";
import { Footer } from "@/components/site/Footer";
import { Eyebrow, Headline, Lede, Reveal, ScrollFade, Section } from "@/components/site/ui";
import { ClosingCTA, MemoryField } from "@/components/site/story";
import { RailwayRoadmap, type Station } from "@/components/site/RailwayRoadmap";

/* The roadmap as a railway: done stations behind the train, the ones still ahead on the dashed line.
   Only what is shipped and what still falls short; no plans beyond that. */
const STATIONS: Station[] = [
    {
        name: "Memory without an LLM", done: true,
        lede: "The foundation: storing and searching with no language model.",
        items: [
            { name: "No LLM in the loop", detail: "Facts, topics, importance and ranking are rules and small fitted models." },
            { name: "Learned ranking and importance", detail: "Logistic models fitted with cross-validation, refit from your own feedback." },
            { name: "Private and shared memories", detail: "Per-agent visibility enforced in SQL, plus a separate vector index for every user." },
            { name: "Rebuild from SQLite", detail: "The vector engine can restart at any time; indexes are restored from the system of record." },
            { name: "Decay and reinforcement", detail: "Recalled memories are reinforced; old, unused, unimportant ones are forgotten." },
            { name: "Search that scales with tenants", detail: "Full-text search is restricted to one user inside the index, so recall time no longer grows with other users’ data." },
        ],
    },
    {
        name: "Honest answers", done: true,
        lede: "Saying “I don’t know” instead of guessing.",
        items: [
            { name: "Answer check", detail: "A local reading-comprehension model declines when no memory answers the question." },
            { name: "Calibrated refusals", detail: "Calibrate the decline decision on a deployment’s own questions and get a certificate bounding wrong refusals." },
            { name: "Unknown-person check", detail: "A question about someone memory has never heard of no longer returns your own facts." },
            { name: "Other people’s facts", detail: "Clauses about someone else — including names typed in lowercase in texts, like “neha works at …” — are not read as answers about you. Questions about a relative or pet are answered only from memories that mention them." },
            { name: "Cautious mode", detail: "A stricter mode that reads with Recallic’s own reader. It declines about twice as many trick questions as the default, and refuses more real ones." },
            { name: "Trust score", detail: "Every answer carries a probability that it is right, combined from the signals Recallic already computes. Its calibration on the current model still needs re-checking." },
        ],
    },
    {
        name: "Facts that stay current", done: true,
        lede: "When something changes, the newer value wins.",
        items: [
            { name: "Newer values win", detail: "Newer values supersede older ones; a denial removes only the value denied." },
            { name: "Conflict alerts", detail: "When a message changes a known fact, the store response says so: the old value, when it was said, and the new one." },
            { name: "Update classifier", detail: "In cautious mode, a trained model recognises updates said without a change word, like “taking the metro to work these days” after an earlier message about the bus. In tests it more than halved stale answers." },
            { name: "Fact half-lives", detail: "Each fact says how likely it is to still be true, learned from how often that kind of fact changed for this user." },
            { name: "Confirmed answers", detail: "When feedback confirms an answer, similar later questions always consider that memory." },
        ],
    },
    {
        name: "Proof you can check", done: true,
        lede: "Every answer explained, every change testable.",
        items: [
            { name: "Receipts on every recall", detail: "Why it answered or declined, the versions involved, and for each fact the rule and exact quote it came from." },
            { name: "Memory tests in CI", detail: "Assert what an agent must remember, and must not invent, in YAML. Deterministic, so a failure means behaviour changed." },
            { name: "Replay and diff", detail: "Rebuild memory from the original messages and see exactly what a rule or model change would alter." },
            { name: "Memory fuzzer", detail: "Generates tests from stored facts — ask it differently, ask about a stranger, change it — and writes failures as runnable memory tests." },
            { name: "Open benchmark harness", detail: "Any memory system behind a small adapter, scored on the same data in the same way." },
        ],
    },
    {
        name: "Yours, everywhere", done: true,
        lede: "Your data, your server, the tools you already use.",
        items: [
            { name: "Verifiable deletion", detail: "Deleting a memory removes every derived copy, checks each store, and returns a receipt in a hash-chained log that never stores the content." },
            { name: "Export, import and MCP", detail: "An open export format, imports from Mem0 exports or plain text, and an MCP server for Claude Desktop, Cursor and other clients." },
            { name: "Integrations", detail: "LangChain and LangGraph, LlamaIndex, Haystack, CrewAI, Pydantic AI, Microsoft Agent Framework, Google ADK, the Vercel AI SDK, n8n, Dify, Langflow, Flowise, Open WebUI and LibreChat." },
            { name: "Proactive recall", detail: "Given what the user just said, surface facts worth keeping in mind — an allergy when they book a restaurant — each with the reason." },
        ],
    },
    {
        name: "Fixing: honest answers", done: false,
        lede: "Gaps we know about, in what it answers.",
        items: [
            { name: "Who said what", detail: "A swap test rejects memories about the wrong person, but most such trap questions are still answered rather than declined." },
            { name: "Over-declining on new data", detail: "The answer check was tuned for 5% wrong refusals on development data; on held-out benchmarks it wrongly declines about 9–10% of answerable questions. Per-deployment calibration is built in; it still needs measuring on fresh data." },
            { name: "Updates in the default mode", detail: "Cautious mode now catches most updates said without a change word; the default mode still sometimes answers with the older value." },
            { name: "Trust score per deployment", detail: "Calibrated on one benchmark, it understated how often answers are right on another. Each deployment can recalibrate it on its own confirmed answers." },
        ],
    },
    {
        name: "Fixing: understanding", done: false,
        lede: "Reading more of what people actually write.",
        items: [
            { name: "Rule-based extraction", detail: "The fact grammar misses phrasings it was not written for." },
            { name: "Implicit facts", detail: "Built and switched off: its precision was well short of the bar for shipping it on. Next: a curated rule set." },
            { name: "A trained extractor", detail: "Distil an LLM’s understanding of phrasing into a small, deterministic model that ships as a file." },
            { name: "Proactive recall uses a fixed table", detail: "Situations are matched by cue words (food, travel, health, gifts, scheduling); others are missed." },
            { name: "Our own test sets are small", detail: "Written by the same author as the rules and evaluated repeatedly. Public benchmarks carry the weight." },
        ],
    },
    {
        name: "Fixing: speed and scale", done: false,
        lede: "Faster, and ready for more users.",
        items: [
            { name: "Answer check costs time", detail: "The reader adds latency on CPU. It stops at the first memory that answers, which roughly halves its cost, and can be switched off." },
            { name: "Single API process", detail: "One process owns SQLite and the background jobs. Scaling out needs a shared database." },
            { name: "Tenants share term statistics", detail: "The importance score’s word-rarity feature is counted across all users; fixing it needs a refit." },
            { name: "Deleted vectors linger", detail: "They stay in the graph, filtered out, until a rebuild. Deletion receipts check the vector is unreachable, not physically erased." },
            { name: "Faster imports and start-up", detail: "Batched storing, a persistent embedding cache, multi-threaded index building and disk-mapped indexes." },
        ],
    },
    {
        name: "On the horizon", done: false,
        lede: "Research directions, without a promise attached.",
        items: [
            { name: "Vector compression", detail: "8-bit quantisation to cut memory use at very large scale." },
            { name: "Adaptive search effort", detail: "Spend more search effort only on queries that need it." },
            { name: "Sharding", detail: "Split indexes across machines." },
        ],
    },
];

export default function RoadmapPage() {
    const done = STATIONS.filter((s) => s.done), ahead = STATIONS.filter((s) => !s.done);
    return (
        <main>
            <Nav />
            <Section hero className="text-center" backdrop={<MemoryField />}>
                <ScrollFade>
                    <Reveal from="fade"><Eyebrow>Roadmap</Eyebrow></Reveal>
                    <Headline as="h1">
                        <Reveal as="span" delay={0.08}>Where we are.</Reveal>
                        <Reveal as="span" delay={0.2} className="text-sheen">What’s still ahead.</Reveal>
                    </Headline>
                    <Reveal delay={0.34}>
                        <Lede className="mx-auto mt-6 max-w-[620px]">
                            {done.length} stations behind us ({done.reduce((n, s) => n + s.items.length, 0)} things shipped),{" "}
                            {ahead.length} still ahead, including every gap we know about. Scroll to ride the line; tap any item
                            for details.
                        </Lede>
                    </Reveal>
                </ScrollFade>
            </Section>

            <Section tone="cloud">
                <RailwayRoadmap stations={STATIONS} />
            </Section>

            <ClosingCTA />
            <Footer />
        </main>
    );
}
