import { AppleCard, Eyebrow, Headline, Lede, Reveal, Section, Stat, Tile } from "@/components/site/ui";
import { mem0Comparison as m, perMillion, plainBench as b, versusMem0, type PlainSystem } from "@/lib/results";

const GH = "https://github.com/Recallic/Recallic/tree/main/eval/results";

/* Out of every 100 questions: right / wrong / "I don't know", as one bar. */
function Bar({ s, highlight = false }: { s: PlainSystem; highlight?: boolean }) {
    const parts = [
        { n: s.right_per_100, label: "right", cls: "bg-good" },
        { n: s.wrong_per_100, label: "wrong", cls: "bg-coral" },
        { n: s.dont_know_per_100, label: "“I don’t know”", cls: "bg-ink-3/40" },
    ];
    return (
        <div>
            <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                <p className={`text-[16px] ${highlight ? "font-semibold text-ink" : "text-ink-2"}`}>{s.label}</p>
                <p className="text-[14px] text-ink-2 tabular-nums">
                    <span className="text-ink font-semibold">{s.right_per_100}</span> right ·{" "}
                    <span className="text-ink font-semibold">{s.wrong_per_100}</span> wrong ·{" "}
                    <span className="text-ink font-semibold">{s.dont_know_per_100}</span> “I don’t know”
                </p>
            </div>
            <div className="mt-2 flex h-4 w-full overflow-hidden rounded-full" role="img"
                 aria-label={`${s.label}: ${s.right_per_100} right, ${s.wrong_per_100} wrong, ${s.dont_know_per_100} I don't know, out of 100`}>
                {parts.map((p) => <div key={p.label} className={p.cls} style={{ width: `${p.n}%` }} />)}
            </div>
        </div>
    );
}

const secs = (ms: number) => (ms < 100 ? (ms / 1000).toFixed(2) : (ms / 1000).toFixed(1));
const per10 = (x: number) => Math.round(x * 10);

/** "a tie", or who leads; "narrowly" when one conversation is not enough to call it (exact McNemar p >= 0.05). */
function rightVerdict() {
    const v = versusMem0(m.significance.recallix);
    return v.lead === "tie" ? "a tie" : `${v.lead}, narrowly`.replace(", narrowly", v.significant ? "" : ", narrowly");
}

export function PlainNumbers() {
    const r = b.systems["recallic+llm"], full = b.systems["full+llm"], kw = b.systems["bm25+llm"];
    const lessText = Math.round(full.tokens_per_question / r.tokens_per_question / 10) * 10;
    const moreWrong = (full.wrong / r.wrong).toFixed(1).replace(/\.0$/, "");
    const rows: [string, string, string, string][] = [
        ["Right answers", `${Math.round(m.accuracy.recallix.accuracy_overall * 100)} of 100`, `${Math.round(m.accuracy.mem0.accuracy_overall * 100)} of 100`, rightVerdict()],
        ["Time to save one message", `${secs(m.store.recallix.ms_p50)} s`, `${secs(m.store.mem0.ms_p50)} s`, "Recallic"],
        ["AI cost to save a million messages", `$${m.store.recallix.usd.toFixed(0)}`, `about $${perMillion(m).toLocaleString("en-US")}`, "Recallic"],
        ["Trick questions it refused to answer", `${per10(m.accuracy.recallix.adversarial_declined)} in 10`, `${per10(m.accuracy.mem0.adversarial_declined)} in 10`, "Mem0"],
    ];
    return (
        <Section tone="cloud" id="numbers">
            <Reveal>
                <Eyebrow tone="muted">In plain numbers</Eyebrow>
                <Headline className="max-w-[760px]">Fewer wrong answers, at a fraction of the cost.</Headline>
                <Lede className="mt-5 max-w-[760px]">
                    We gave an AI a long chat it had never seen ({m.scope.messages} messages between two people) and asked it{" "}
                    {b.real_questions} questions about it, plus {b.trick_questions} trick questions about things that were never said.
                    The AI was the same every time; only where its memory came from changed.
                </Lede>
            </Reveal>

            <Reveal delay={0.05}>
                <div className="mt-12 rounded-[24px] card-edge p-6 md:p-8">
                    <p className="type-eyebrow text-ink-2 mb-6">Out of every 100 questions</p>
                    <div className="grid gap-7">
                        <Bar s={r} highlight />
                        <Bar s={full} />
                        <Bar s={kw} />
                    </div>
                    <div className="mt-6 flex flex-wrap gap-x-6 gap-y-2 text-[13px] text-ink-2">
                        <span className="inline-flex items-center gap-2"><span className="h-3 w-3 rounded-full bg-good" />right</span>
                        <span className="inline-flex items-center gap-2"><span className="h-3 w-3 rounded-full bg-coral" />wrong</span>
                        <span className="inline-flex items-center gap-2"><span className="h-3 w-3 rounded-full bg-ink-3/40" />“I don’t know”</span>
                    </div>
                    <p className="mt-6 text-[15px] text-ink-2 max-w-[760px]">
                        Handing the AI the whole chat gets more answers right, but it makes {moreWrong}× as many mistakes and sends
                        about {lessText}× more text on every question. Recallic says “I don’t know” instead of guessing.
                    </p>
                </div>
            </Reveal>

            <div className="mt-5 grid gap-5 md:grid-cols-3">
                <AppleCard lag={0} className="h-full"><Tile className="apple-card h-full">
                    <Stat value={`${Math.round(r.tricked_per_10)} in 10`} label="trick questions it fell for"
                        sub={`With the whole chat: ${Math.round(full.tricked_per_10)} in 10. A trick question asks about something that was never said; the right answer is “I don’t know”.`} />
                </Tile></AppleCard>
                <AppleCard lag={1} className="h-full"><Tile className="apple-card h-full">
                    <Stat value={`${lessText}× less`} label="text sent to the AI per question"
                        sub={`About ${r.tokens_per_question.toLocaleString("en-US")} tokens instead of ${full.tokens_per_question.toLocaleString("en-US")}: a smaller AI bill and faster replies.`} />
                </Tile></AppleCard>
                <AppleCard lag={2} className="h-full"><Tile className="apple-card h-full">
                    <Stat value="0" label="AI calls to save or find a memory"
                        sub="Saving and searching run on small models on your own server, so they cost nothing per message." />
                </Tile></AppleCard>
            </div>

            <Reveal delay={0.1}>
                <div className="mt-12 rounded-[24px] card-edge p-6 md:p-8">
                    <p className="type-eyebrow text-ink-2 mb-2">Head to head with Mem0</p>
                    <p className="text-[15px] text-ink-2 max-w-[760px]">
                        Same {m.scope.questions} questions, same AI writing and grading the answers. Recallic as of {m.dates.recallix};
                        Mem0 {m.setup.mem0.split(" ")[1]}, its latest release (results from {m.dates.mem0}).
                    </p>
                    {/* phones: one block per row; wider screens: the table */}
                    <dl className="mt-6 md:hidden">
                        {rows.map(([what, a, c, better]) => (
                            <div key={what} className="border-t border-line py-3">
                                <dt className="text-[14px] text-ink-2">{what}</dt>
                                <dd className="mt-1 text-[15px] text-ink tabular-nums">
                                    Recallic <strong>{a}</strong> · Mem0 <strong>{c}</strong>
                                    <span className="text-ink-2"> · better: {better}</span>
                                </dd>
                            </div>
                        ))}
                    </dl>
                    <div className="mt-6 hidden md:block">
                        <table className="w-full text-left text-[15px]">
                            <thead>
                                <tr className="text-ink-2 text-[13px]">
                                    <th className="py-2 pr-4 font-normal"></th>
                                    <th className="py-2 pr-4 font-semibold text-ink">Recallic</th>
                                    <th className="py-2 pr-4 font-semibold text-ink">Mem0</th>
                                    <th className="py-2 font-normal">Better</th>
                                </tr>
                            </thead>
                            <tbody>
                                {rows.map(([what, a, c, better]) => (
                                    <tr key={what} className="border-t border-line">
                                        <td className="py-3 pr-4 text-ink-2">{what}</td>
                                        <td className="py-3 pr-4 text-ink tabular-nums">{a}</td>
                                        <td className="py-3 pr-4 text-ink tabular-nums">{c}</td>
                                        <td className="py-3 text-ink-2">{better}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                    {m.accuracy.recallix_cautious && m.accuracy.recallix_helpful && (
                        <p className="mt-5 text-[15px] text-ink-2 max-w-[760px]">
                            Recallic&rsquo;s other modes on the same questions:{" "}
                            <strong className="text-ink">cautious</strong> {Math.round(m.accuracy.recallix_cautious.accuracy_overall * 100)} right and refuses{" "}
                            {Math.round(m.accuracy.recallix_cautious.adversarial_declined * 100)}% of trick questions;{" "}
                            <strong className="text-ink">helpful</strong> {Math.round(m.accuracy.recallix_helpful.accuracy_overall * 100)} right;{" "}
                            <strong className="text-ink">deep recall</strong> {Math.round(m.accuracy.recallix_deep.accuracy_overall * 100)} right. (Mem0 refuses{" "}
                            {Math.round(m.accuracy.mem0.adversarial_declined * 100)}%.)
                        </p>
                    )}
                    <p className="mt-6 text-[13px] text-ink-3 max-w-[760px]">
                        Both comparisons use one conversation from the public LoCoMo benchmark, so read them as a first look, not a
                        verdict. Every question, answer and grade is on GitHub:{" "}
                        <a className="text-accent underline" href={`${GH}/bench_locomo`}>the 100-question comparison</a>,{" "}
                        <a className="text-accent underline" href={`${GH}/mem0_comparison`}>the Mem0 comparison</a>.{" "}
                        For engineers: <a className="text-accent underline" href="/benchmark">the full benchmarks</a>.{" "}
                        <a className="text-accent underline" href="/compare">How Recallic compares with Mem0, Zep and Letta</a>.
                    </p>
                </div>
            </Reveal>
        </Section>
    );
}
