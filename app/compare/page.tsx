import type { Metadata } from "next";
import { Nav } from "@/components/site/Nav";
import { Footer } from "@/components/site/Footer";
import { ButtonLink, DataTable, Eyebrow, Headline, Lede, Section } from "@/components/site/ui";
import { changingFacts as cf, mem0Comparison as m, memoryAgentBench as mab, memoryBench as mb, perMillion, readiness as rd, versusMem0 } from "@/lib/results";

/* Recallic vs Mem0, Zep and Letta. Every Mem0 number is read from eval/results/mem0_comparison/summary.json; Zep and Letta
   are described from their own public documentation only (not benchmarked by us), and the page says so. */

const GH = "https://github.com/Recallic/Recallic/tree/main/eval/results/mem0_comparison";
const GH_CF = GH + "/asof-fresh4-2026-12-03";
const GH_MAB = "https://github.com/Recallic/Recallic/tree/main/eval/results/memoryagentbench";
const GH_MB = "https://github.com/Recallic/Recallic/blob/main/eval/memorybench/PROTOCOL.md";
const GH_MB_RUN = "https://github.com/Recallic/Recallic/tree/main/eval/results/memorybench/longmemeval-s-2026-12-06";
const GH_RD = "https://github.com/Recallic/Recallic/tree/main/eval/readiness";
const DESCRIPTION = "How Recallic compares with Mem0, Zep and Letta: a self-hosted memory layer for AI agents that stores and searches " +
    "without LLM calls and says when it doesn't know. Measured head-to-head with Mem0 and Zep's Graphiti, and on the public " +
    "MemoryAgentBench; Letta compared by design.";

export const metadata: Metadata = {
    title: "Recallic vs Mem0, Zep and Letta",
    description: DESCRIPTION,
    alternates: { canonical: "/compare" },
    openGraph: { title: "Recallic vs Mem0, Zep and Letta", description: DESCRIPTION, url: "/compare", images: ["/opengraph-image.png"] },
    twitter: { card: "summary_large_image", title: "Recallic vs Mem0, Zep and Letta", description: DESCRIPTION, images: ["/twitter-image.png"] },
};

const per100 = (x: number) => Math.round(x * 100);
const secs = (ms: number) => (ms < 100 ? (ms / 1000).toFixed(2) : (ms / 1000).toFixed(1));

export default function ComparePage() {
    const r = m.accuracy.recallix, z = m.accuracy.mem0, adv = m.scope.adversarial;
    const v = versusMem0(m.significance.recallix);
    const sig = m.significance.recallix.all;
    const callsPerMsg = m.mem0_store_cost.llm_calls_per_message.toFixed(1);
    const mem0Rows: React.ReactNode[][] = [
        ["Right answers (all " + m.scope.questions + " questions)", `${per100(r.accuracy_overall)} of 100`, `${per100(z.accuracy_overall)} of 100`],
        ["Right answers (the " + m.scope.answerable + " real questions)", `${per100(r.accuracy_answerable)} of 100`, `${per100(z.accuracy_answerable)} of 100`],
        ["Trick questions declined (asked about things never said)", `${Math.round(r.adversarial_declined * adv)} of ${adv}`, `${Math.round(z.adversarial_declined * adv)} of ${adv}`],
        ["LLM calls to save the chat", "0", `about ${m.store.mem0.llm_calls.toLocaleString("en-US")} (${callsPerMsg} per message)`],
        ["Time to save one message (median)", `${secs(m.store.recallix.ms_p50)} s`, `${secs(m.store.mem0.ms_p50)} s`],
        ["AI cost to save a million messages", "$0", `about $${perMillion(m).toLocaleString("en-US")}`],
    ];
    const glance: React.ReactNode[][] = [
        ["What it is", "A memory layer you add to your agent", "A memory layer (library and managed platform)",
            "A memory service on a temporal knowledge graph (Graphiti)", "An agent framework whose agents manage their own memory"],
        ["Calls an LLM to save memories", "No: local models only", `Yes (we measured ${callsPerMsg} calls per message)`,
            "Yes: an LLM extracts entities and facts into the graph", "Yes: the agent decides what to write, through tool calls"],
        ["Self-hosting", "Yes, one Docker command", "Yes (open-source library), or managed cloud",
            "Zep Cloud is managed; its self-hosted Community Edition is deprecated. Graphiti can be self-hosted with your own graph database",
            "Yes (open-source server), or Letta Cloud"],
        ["When nothing stored answers", "Says so (built-in answer check)", "Returns the closest matches; your model decides",
            "Returns search results; your model decides", "The agent decides"],
        ["Licence", "Server: FSL-1.1-ALv2 (source available). SDKs and integrations: Apache-2.0", "Apache-2.0",
            "Graphiti: Apache-2.0. Zep Cloud: commercial", "Apache-2.0"],
        ["Benchmarked by us", "Yes, every run is public", "Yes, head to head (below)",
            "Graphiti, Zep's open-source engine: on facts that change over time (below)", "Not yet"],
    ];
    const sigM = cf.significance.mem0 as { only_recallic_right: number; only_other_right: number; p: number };
    const sigG = cf.significance.graphiti as { only_recallic_right: number; only_other_right: number; p: number };
    const rc = cf.systems.recallic_combo, rp = cf.systems.recallic, m0 = cf.systems.mem0, gz = cf.systems.graphiti;
    const changingRows: React.ReactNode[][] = [
        [`Right answers (of ${rc.total} questions)`, <strong key="r">{rc.correct}</strong>, m0.correct, gz.correct],
        ["Wrong answers", rc.wrong, m0.wrong, gz.wrong],
        ["Said \u201cI don\u2019t know\u201d", rc.declined, m0.declined, gz.declined],
        [`Right on questions about a past time (of ${rc.asOf.total})`, rc.asOf.correct, m0.asOf.correct, gz.asOf.correct],
        ["OpenAI calls to save and search", "0", cf.apiCalls.mem0.toLocaleString("en-US"), cf.apiCalls.graphiti.toLocaleString("en-US")],
        ["Time to save one message (median)", `${secs(rc.storeMs ?? 0)} s`, `${secs(m0.storeMs ?? 0)} s`, `${secs(gz.storeMs ?? 0)} s`],
        ["Time to recall (median)", `${secs(rc.recallMs ?? 0)} s`, `${secs(m0.recallMs ?? 0)} s`, `${secs(gz.recallMs ?? 0)} s`],
    ];
    const pub = mab.published.rows, rc5 = mab.recallic.chunk512, rc4 = mab.recallic.chunk4096;
    const mabRows: React.ReactNode[][] = [
        [<strong key="r5">Recallic</strong>, mab.published.chunk_size.rag_agents, <strong key="r5s">{rc5.sh}</strong>, rc5.mh],
        ["HippoRAG-v2", mab.published.chunk_size.rag_agents, pub["HippoRAG-v2"].fc_sh, pub["HippoRAG-v2"].fc_mh],
        ["BM25 keyword search", mab.published.chunk_size.rag_agents, pub["BM25"].fc_sh, pub["BM25"].fc_mh],
        [<strong key="r4">Recallic</strong>, mab.published.chunk_size.memory_agents, <strong key="r4s">{rc4.sh}</strong>, rc4.mh],
        ["Cognee", mab.published.chunk_size.memory_agents, pub["Cognee"].fc_sh, pub["Cognee"].fc_mh],
        ["Mem0", mab.published.chunk_size.memory_agents, pub["Mem0"].fc_sh, pub["Mem0"].fc_mh],
        ["Zep", mab.published.chunk_size.memory_agents, pub["Zep"].fc_sh, pub["Zep"].fc_mh],
        ["gpt-4o-mini reading all 262k tokens", "\u2013", pub["GPT-4o-mini (whole context)"].fc_sh, pub["GPT-4o-mini (whole context)"].fc_mh],
    ];
    const timesMem0 = (rc4.sh / pub["Mem0"].fc_sh).toFixed(1);
    const versions = ["First version", "Any verb, value first", "Plus a value check (current)"];
    const freshRows: React.ReactNode[][] = mab.fresh.map((f, i) => [
        `Set ${i + 1}`, versions[i], f.off.sh, <strong key={i}>{f.on.sh}</strong>, `${f.off.mh} \u2192 ${f.on.mh}`]);
    const pct = (n: number, d: number) => `${Math.round((1000 * n) / d) / 10}%`;
    const mbTypes: [string, string][] = [
        ["single-session-assistant", "Something the assistant said"], ["single-session-user", "Something the user said"],
        ["knowledge-update", "A fact that changed later"], ["temporal-reasoning", "When something happened"],
        ["multi-session", "Combining several conversations"], ["single-session-preference", "What the user likes"]];
    const mbRows: React.ReactNode[][] = mbTypes.map(([k, label]) => {
        const t = mb.by_type[k];
        return [label, t.total, `${t.correct} (${pct(t.correct, t.total)})`, pct(Math.round(t.hit_at_10 * t.total), t.total)];
    });
    const ck = rd.checks;
    const cw = ck.concurrent_writes as unknown as { writes: number; stored: number; distinct: number; errors: number; seconds: number };
    const sc = ck.scale as unknown as { memories: number; store_seconds: number; stores_per_second: number;
        recall_ms_p50: number; recall_ms_p95: number; planted_found: string };
    const cu = ck.cross_user_isolation as unknown as { bob_recall_as_alice_status: number; bob_store_as_alice_status: number };
    const ok = (name: string) => (ck[name]?.passed ? "Pass" : "Fail");
    const readyRows: React.ReactNode[][] = [
        ["Agent B finds agent A\u2019s shared decision", ok("cross_agent_shared"), `answered \u201c${String(ck.cross_agent_shared.answer)}\u201d`],
        ["Agent B cannot see agent A\u2019s private memory", ok("private_isolation"), "A still finds it"],
        ["One user\u2019s key never reads or writes another user\u2019s memory", ok("cross_user_isolation"),
            `refused (${cu.bob_recall_as_alice_status} / ${cu.bob_store_as_alice_status}); an app\u2019s service key may act for its users`],
        ["A decision changes: the new one is answered", ok("knowledge_update"),
            `answered \u201c${String(ck.knowledge_update.answer)}\u201d; the old value is not shown`],
        ["\u201cWhy did we pick it?\u201d finds the reason", ok("decision_why"), `reason ranked #${String(ck.decision_why.reason_rank)}`],
        [`8 agents writing at once (${cw.writes} writes)`, ok("concurrent_writes"),
            `${cw.distinct} stored once each, ${cw.errors} errors, ${cw.seconds} s`],
        ["Delete a memory; erase a user", ok("deletion"), "never shown again; other users untouched"],
        [`${sc.memories.toLocaleString("en-US")} memories in one store`, ok("scale"),
            `recall ${Math.round(sc.recall_ms_p50)} ms median, ${Math.round(sc.recall_ms_p95)} ms at p95; planted facts found ${sc.planted_found}`],
    ];
    return (
        <main>
            <Nav />
            <Section hero>
                <Eyebrow>Compare</Eyebrow>
                <Headline as="h1">Recallic vs Mem0, Zep and Letta.</Headline>
                <Lede className="mt-6 max-w-[720px]">
                    All four give AI agents memory that lasts between chats. Recallic is the one that never calls an LLM to save or
                    search, runs on your own server, and says &ldquo;I don&rsquo;t know&rdquo; when nothing it stored answers. Below:
                    measured head-to-heads with Mem0 and Zep&rsquo;s Graphiti, and an honest look at where each is the better fit.
                </Lede>
            </Section>

            <Section tone="cloud">
                <Eyebrow>At a glance</Eyebrow>
                <div className="mt-6">
                    <DataTable head={["", "Recallic", "Mem0", "Zep", "Letta"]} rows={glance} wrap />
                </div>
                <p className="mt-5 text-[13px] text-ink-3 max-w-[760px]">
                    Mem0 figures are measured (below). Zep and Letta are described from their own documentation as of December 2026
                    (<a className="text-accent underline" href="https://help.getzep.com/ce-deprecation-notice">Zep Community Edition notice</a>,{" "}
                    <a className="text-accent underline" href="https://github.com/getzep/graphiti">Graphiti</a>,{" "}
                    <a className="text-accent underline" href="https://docs.letta.com/guides/agents/architectures/memgpt">Letta memory</a>);
                    we have not benchmarked them. Spotted something out of date? Open an issue on GitHub and we will fix it.
                </p>
            </Section>

            <Section>
                <Eyebrow>Recallic vs Mem0, measured</Eyebrow>
                <Headline>Slightly more right, far cheaper and faster to save.</Headline>
                <Lede className="mt-5 max-w-[760px]">
                    Same {m.scope.messages}-message conversation from the public LoCoMo benchmark, same {m.scope.questions} questions,
                    the same AI writing and grading every answer. Recallic as of {m.dates.recallix}; Mem0 {m.setup.mem0.split(" ")[1]},
                    its latest release.
                </Lede>
                <div className="mt-8">
                    <DataTable head={["", "Recallic", "Mem0"]} rows={mem0Rows} />
                </div>
                <div className="mt-6 space-y-3 text-[15px] text-ink-2 max-w-[760px] leading-relaxed">
                    <p>
                        <strong className="text-ink">Where Mem0 does better:</strong> it declined more of the trick questions
                        ({Math.round(z.adversarial_declined * adv)} of {adv} against {Math.round(r.adversarial_declined * adv)}).
                    </p>
                    <p>
                        <strong className="text-ink">How sure is the accuracy lead?</strong> Not very. Recallic answered {sig.only_recallix_right} questions
                        that Mem0 missed and Mem0 answered {sig.only_mem0_right} that Recallic missed; on one conversation that
                        difference {v.significant ? "is" : "is not"} statistically significant (p = {sig.p}). Read it as
                        &ldquo;at least as accurate&rdquo;, not &ldquo;better&rdquo;.
                    </p>
                    <p>
                        <strong className="text-ink">The cost gap is not close.</strong> Mem0 asks an LLM to extract memories from every
                        message, so its bill grows with every message saved. Recallic stores with small local models: no calls, no bill.
                        Mem0&rsquo;s timings include its calls to OpenAI.
                    </p>
                    <p className="text-[13px] text-ink-3">
                        Every question, answer and grade: <a className="text-accent underline" href={GH}>eval/results/mem0_comparison</a>.
                    </p>
                </div>
            </Section>

            <Section tone="cloud">
                <Eyebrow>Facts that change over time, measured</Eyebrow>
                <Headline>The most right answers when facts change.</Headline>
                <Lede className="mt-5 max-w-[760px]">
                    People change jobs, cities and managers. We asked {rc.total} questions such as &ldquo;Where did I work in
                    2024?&rdquo;, &ldquo;Who was my manager before Arjun?&rdquo; and &ldquo;Which gym do I go to now?&rdquo; about
                    short chat histories, on a fresh test set written independently and run once. Recallic, Mem0 and Zep&rsquo;s
                    open-source engine Graphiti each fed the same AI (gpt-4o-mini), with the same prompt.
                </Lede>
                <div className="mt-8">
                    <DataTable head={["", "Recallic", "Mem0", "Zep (Graphiti)"]} rows={changingRows} />
                </div>
                <div className="mt-6 space-y-3 text-[15px] text-ink-2 max-w-[760px] leading-relaxed">
                    <p>
                        <strong className="text-ink">How Recallic was used:</strong> <code>mem.answer()</code> from the SDK. Your AI
                        answers from Recallic&rsquo;s dated memories; when it says it doesn&rsquo;t know, Recallic&rsquo;s own checked
                        answer is used if its reader is confident. Recallic only as context for the AI got {rp.correct} right
                        and {rp.wrong} wrong.
                    </p>
                    <p>
                        <strong className="text-ink">Where the others do better:</strong> Mem0 gave {m0.wrong === 0 ? "no" : m0.wrong} wrong
                        answers to Recallic&rsquo;s {rc.wrong}; on {rc.total} questions that difference is within noise.
                    </p>
                    <p>
                        <strong className="text-ink">How sure is the lead?</strong> Recallic answered {sigM.only_recallic_right} questions
                        Mem0 missed and Mem0 {sigM.only_other_right} that Recallic missed (p = {sigM.p}); against Graphiti
                        {" "}{sigG.only_recallic_right} to {sigG.only_other_right} (p = {sigG.p}). Both are statistically significant,
                        on one test set of {rc.total} questions.
                    </p>
                    <p>
                        <strong className="text-ink">The same as above for cost:</strong> Mem0 and Graphiti call an LLM for every saved
                        message; Recallic saves with small local models, with no calls. Their timings include their calls to OpenAI.
                    </p>
                    <p className="text-[13px] text-ink-3">
                        Graphiti is what Zep Cloud is built on; we ran the open-source library, not the Zep Cloud service. Every
                        question, answer and the protocol (written before the run): <a className="text-accent underline" href={GH_CF}>eval/results/mem0_comparison/asof-fresh4-2026-12-03</a>.
                    </p>
                </div>
            </Section>

            <Section>
                <Eyebrow>A public benchmark: MemoryAgentBench</Eyebrow>
                <Headline>{timesMem0}&times; Mem0 on facts that get overwritten.</Headline>
                <Lede className="mt-5 max-w-[760px]">
                    MemoryAgentBench&rsquo;s FactConsolidation test (ICLR 2026) gives a memory 262,000 tokens of numbered facts in
                    which later facts overwrite earlier ones, then asks 100 single-hop questions (&ldquo;Who founded X?&rdquo;)
                    and 100 multi-hop questions (&ldquo;Where was the founder of X born?&rdquo;). The same AI (gpt-4o-mini), the
                    benchmark&rsquo;s own prompt and scoring, top 10 results. We ran Recallic with the paper&rsquo;s two chunk
                    sizes; the other rows are the paper&rsquo;s.
                </Lede>
                <div className="mt-8">
                    <DataTable head={["", "Chunk size (tokens)", "Single-hop (of 100)", "Multi-hop (of 100)"]} rows={mabRows} />
                </div>
                <div className="mt-6 space-y-3 text-[15px] text-ink-2 max-w-[760px] leading-relaxed">
                    <p>
                        <strong className="text-ink">Like for like:</strong> the paper runs search systems such as BM25 and
                        HippoRAG-v2 on {mab.published.chunk_size.rag_agents}-token chunks and memory layers such as Mem0 and Zep on
                        {" "}{mab.published.chunk_size.memory_agents}-token chunks, so Recallic was run both ways. Multi-hop stays hard
                        for every system.
                    </p>
                    <p>
                        <strong className="text-ink">Told one fact at a time.</strong> Apps usually hand memory one statement at a
                        time. Recallic now drops a memory when a later one restates it with a new value (&ldquo;X was developed by
                        Apple&rdquo; &rarr; &ldquo;X was developed by Boeing&rdquo;), without any LLM call. Tested on three fresh sets
                        in the benchmark&rsquo;s format, each written by a separate agent that never saw Recallic&rsquo;s code, run
                        once per version:
                    </p>
                </div>
                <div className="mt-6">
                    <DataTable head={["", "Version", "Single-hop, before", "Single-hop, after", "Multi-hop, before \u2192 after"]} rows={freshRows} />
                </div>
                <p className="mt-6 text-[15px] text-ink-2 max-w-[760px] leading-relaxed">
                    <strong className="text-ink">Multi-hop, without an LLM:</strong> &ldquo;Where was the author of X born?&rdquo;
                    needs a second fact that shares no words with the question. Recallic now follows the name the first fact
                    gives (&ldquo;The author of X is Y&rdquo;, then &ldquo;Y was born in &hellip;&rdquo;). On a fourth fresh set of 100
                    multi-hop questions it went from {mab.multiHop.off} to {mab.multiHop.on} right, single-hop
                    {mab.multiHop.singleOn === mab.multiHop.singleOff ? ` unchanged at ${mab.multiHop.singleOn}%` : ` ${mab.multiHop.singleOff}% to ${mab.multiHop.singleOn}%`}, and recall on the LoCoMo conversations was identical.
                    That was the full search for each name. The default since then is a faster version (recall about
                    2.7&times; quicker on fact lists): on the same set it gets {mab.multiHop.fast} multi-hop right and{" "}
                    {mab.multiHop.singleFast}% single-hop. If multi-hop accuracy over large fact lists matters more to you than
                    speed, set <code>recall.multi_hop.fast: false</code>.
                    Answered by Gemini, so these numbers compare with each other, not with the table above.
                </p>
                <p className="mt-5 text-[13px] text-ink-3 max-w-[760px]">
                    Published rows: <a className="text-accent underline" href={mab.published.url}>Hu et al., Table 3</a>, run by the
                    paper&rsquo;s authors with GPT-4o-mini; Recallic&rsquo;s runs are ours, with the same protocol. The rule leaves
                    questions, events and &ldquo;I / you&rdquo; preferences alone: across 1.8 million message pairs of the LoCoMo
                    conversations and our own test chats it fired zero times. Multi-hop on the fresh sets is a percentage of 50
                    questions. Every answer and the protocol, written before each run:{" "}
                    <a className="text-accent underline" href={GH_MAB}>eval/results/memoryagentbench</a>.
                </p>
            </Section>

            <Section tone="cloud">
                <Eyebrow>Someone else&rsquo;s harness: MemoryBench</Eyebrow>
                <Headline>{mb.correct} of {mb.total} on LongMemEval, graded by someone else.</Headline>
                <Lede className="mt-5 max-w-[760px]">
                    MemoryBench is Supermemory&rsquo;s open harness for memory layers: the same questions, answer prompt, judge
                    and scoring for every system. We added Recallic as a provider and ran all {mb.total} LongMemEval-S
                    questions once, each a long chat history followed by a question, with {mb.answering_model} answering
                    and judging. Search found the session holding the answer in its top 10 for {pct(Math.round(mb.hit_at_10 * mb.total), mb.total)} of
                    questions; the model was given {mb.context_tokens_mean.toLocaleString("en-US")} tokens of memories per question.
                </Lede>
                <div className="mt-8">
                    <DataTable head={["Question asks about", "Questions", "Right", "Answer found in top 10"]} rows={mbRows} />
                </div>
                <div className="mt-6 space-y-3 text-[15px] text-ink-2 max-w-[760px] leading-relaxed">
                    <p>
                        <strong className="text-ink">Not comparable with other published LongMemEval scores:</strong> most use
                        larger answering models and their own prompts. A fair comparison is another system run in this harness
                        with the same models.
                    </p>
                    <p>
                        <strong className="text-ink">Where it falls short:</strong> on what the user likes and on combining
                        several conversations, search usually finds the evidence but the top 10 memories are not enough for the
                        model to answer. That is the next thing we are working on, tested on our own sets, not on LongMemEval.
                    </p>
                    <p className="text-[13px] text-ink-3">
                        Setup, rules and how to rerun it: <a className="text-accent underline" href={GH_MB}>eval/memorybench</a>.
                        The harness&rsquo;s own report, every answer included:{" "}
                        <a className="text-accent underline" href={GH_MB_RUN}>eval/results/memorybench</a>.
                    </p>
                </div>
            </Section>

            <Section>
                <Eyebrow>Ready for several agents and users</Eyebrow>
                <Headline>{rd.passed} of {rd.total} multi-agent checks pass.</Headline>
                <Lede className="mt-5 max-w-[760px]">
                    What a team checks before giving several agents and people one memory: who can see what, what happens when
                    agents write at once, when a decision changes, when data is deleted, and at 100,000 memories. Run against
                    the real server, with no LLM, by one script anyone can rerun.
                </Lede>
                <div className="mt-8">
                    <DataTable head={["Check", "Result", "Detail"]} rows={readyRows} wrap />
                </div>
                <div className="mt-6 space-y-3 text-[15px] text-ink-2 max-w-[760px] leading-relaxed">
                    <p>
                        <strong className="text-ink">What is not there yet:</strong> memory shared above one user (a team or a
                        whole company), permissions per space, and an audit log of who read what. Agent names are labels chosen by
                        the caller, not a security boundary. These are the next version&rsquo;s work.
                    </p>
                    <p className="text-[13px] text-ink-3">
                        Storing the {sc.memories.toLocaleString("en-US")} memories took {Math.round(sc.store_seconds / 60)} minutes on a
                        laptop ({Math.round(sc.stores_per_second)} per second, each fully indexed). Script and results:{" "}
                        <a className="text-accent underline" href={GH_RD}>eval/readiness</a>, run {rd.date}.
                    </p>
                </div>
            </Section>

            <Section tone="cloud">
                <Eyebrow>Which one should you use?</Eyebrow>
                <div className="mt-6 grid gap-5 md:grid-cols-2">
                    {[
                        ["Recallic", "You want memory you run yourself, with no LLM bill for storing, facts that stay current when users change them, and an agent that admits when it doesn't know."],
                        ["Mem0", "You want a managed memory platform and are happy to pay for an LLM call on each saved message. In our test it also declined slightly more trick questions."],
                        ["Zep", "You need facts with explicit time validity and relationships between entities in a knowledge graph, and you're fine with a managed cloud, or running Graphiti with your own graph database and LLM."],
                        ["Letta", "You want a whole agent framework where the agent edits its own memory, rather than a memory layer added to the agent you already have."],
                    ].map(([name, when]) => (
                        <div key={name} className="rounded-[24px] card-edge p-7">
                            <p className="type-eyebrow text-accent mb-2">Choose {name} if</p>
                            <p className="text-[16px] text-ink leading-relaxed">{when}</p>
                        </div>
                    ))}
                </div>
                <div className="mt-10 flex flex-wrap items-center gap-6">
                    <ButtonLink href="/sdk">Get started</ButtonLink>
                    <ButtonLink href="/demo" variant="link">Try it in your browser</ButtonLink>
                    <ButtonLink href="/benchmark" variant="link">All benchmarks</ButtonLink>
                </div>
            </Section>
            <Footer />
        </main>
    );
}
