import type { Metadata } from "next";
import { Nav } from "@/components/site/Nav";
import { Footer } from "@/components/site/Footer";
import { ButtonLink, DataTable, Eyebrow, Headline, Lede, Section } from "@/components/site/ui";
import { mem0Comparison as m, perMillion, versusMem0 } from "@/lib/results";

/* Recallic vs Mem0, Zep and Letta. Every Mem0 number is read from eval/results/mem0_comparison/summary.json; Zep and Letta
   are described from their own public documentation only (not benchmarked by us), and the page says so. */

const GH = "https://github.com/Recallic/Recallic/tree/main/eval/results/mem0_comparison";
const DESCRIPTION = "How Recallic compares with Mem0, Zep and Letta: a self-hosted memory layer for AI agents that stores and searches " +
    "without LLM calls and says when it doesn't know. Measured head-to-head with Mem0; Zep and Letta compared by design.";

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
        ["Benchmarked by us", "Yes, every run is public", "Yes, head to head (below)", "Not yet", "Not yet"],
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
                    a measured head-to-head with Mem0, and an honest look at where Zep and Letta are the better fit.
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
