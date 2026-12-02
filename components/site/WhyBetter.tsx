import { AppleCard, Eyebrow, Headline, Lede, Reveal, Section, Tile } from "@/components/site/ui";
import { INTEGRATIONS } from "@/lib/integrations";
import { mem0Comparison as m, perMillion } from "@/lib/results";

/* "Why it's better", in plain words. Numbers come from eval/results (mem0_comparison/summary.json). */
export function WhyBetter() {
    const saveSecs = (m.store.recallix.ms_p50 / 1000).toFixed(2);
    const reasons: { title: string; body: string; example?: string }[] = [
        {
            title: "It would rather say “I don’t know” than make things up.",
            body: "Before your AI answers, Recallic checks whether anything it remembers actually answers the question. If nothing does, it says so, so your AI doesn’t invent your users’ past.",
            example: "Asked “What is my dog’s name?” when it was never said: “I don’t have a record of that.”",
        },
        {
            title: "Remembering costs nothing.",
            body: `Other memory tools call an AI model every time they save a message, and you pay for each call. Recallic saves without calling any AI: about ${saveSecs} seconds per message, and no bill.`,
            example: `Saving a million messages: $0 with Recallic, about $${perMillion(m).toLocaleString("en-US")} with Mem0 (measured on a ${m.scope.messages}-message chat).`,
        },
        {
            title: "It keeps facts up to date.",
            body: "People change jobs, move house, switch gyms. When a newer message replaces an older fact, Recallic answers with the new one.",
            example: "“I live in Pune”, then weeks later “moved to Mumbai”: asked where they live, it says Mumbai.",
        },
        {
            title: "Your users’ data stays on your server.",
            body: "Recallic runs on your own machine or cloud with one Docker command. Nothing is sent to us or to an AI company to store or search memories.",
        },
        {
            title: "It works with the tools you already use.",
            body: `${INTEGRATIONS.length} ready-made integrations, including ${INTEGRATIONS.slice(0, 6).map((i) => i.name).join(", ")} and more, plus any MCP app such as Claude Desktop or Cursor.`,
        },
        {
            title: "Every number is public.",
            body: "Every result on this page comes from tests anyone can rerun. Each question, answer and grade is on GitHub, including the ones where a competitor did better.",
        },
    ];
    return (
        <Section id="why">
            <Reveal>
                <Eyebrow tone="muted">Why Recallic</Eyebrow>
                <Headline className="max-w-[760px]">Why it’s better.</Headline>
                <Lede className="mt-5 max-w-[680px]">
                    Most AI memory tools try to remember everything and hope the AI sorts it out. Recallic is built to be
                    trustworthy instead.
                </Lede>
            </Reveal>
            <div className="mt-12 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
                {reasons.map((r, i) => (
                    <AppleCard key={r.title} lag={i % 3} className="h-full">
                        <Tile className="apple-card h-full">
                            <h3 className="text-[20px] font-semibold leading-snug text-ink">{r.title}</h3>
                            <p className="mt-3 text-[15px] leading-relaxed text-ink-2">{r.body}</p>
                            {r.example && <p className="mt-4 rounded-2xl bg-ink/5 px-4 py-3 text-[14px] leading-relaxed text-ink-2">{r.example}</p>}
                        </Tile>
                    </AppleCard>
                ))}
            </div>
        </Section>
    );
}
