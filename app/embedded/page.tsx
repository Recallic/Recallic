import type { Metadata } from "next";
import { Nav } from "@/components/site/Nav";
import { Footer } from "@/components/site/Footer";
import { ButtonLink, CodeBlock, DataTable, Eyebrow, Headline, Lede, Section } from "@/components/site/ui";
import { embedded as e } from "@/lib/results";

/* Embedded mode: pip install "recallic[local]". Every number is read from eval/results/embedded (package_2026-12-03.json,
   locomo_dev_onnx.json) and eval/results/ranking/locomo_dev_c100.json. */

const GH = "https://github.com/Recallic/Recallic/tree/main/eval/results/embedded";
const DESCRIPTION = "Run Recallic inside your own Python app: pip install \"recallic[local]\" and LocalMemory(\"./data\"). " +
    "The same LLM-free memory as the server, with no server, no Docker and no torch.";

export const metadata: Metadata = {
    title: "Embedded mode: Recallic inside your app",
    description: DESCRIPTION,
    alternates: { canonical: "/embedded" },
    openGraph: { title: "Embedded mode: Recallic inside your app", description: DESCRIPTION, url: "/embedded", images: ["/opengraph-image.png"] },
    twitter: { card: "summary_large_image", title: "Embedded mode: Recallic inside your app", description: DESCRIPTION, images: ["/twitter-image.png"] },
};

const INSTALL = `pip install "recallic[local]"`;

const USAGE = `from recallic import LocalMemory

mem = LocalMemory("./recallic-data")           # a folder; created on first use

mem.store("I worked at Infosys for three years.")
mem.store("I joined Zoho last week!")

out = mem.recall("Where do I work?")
print(out["status"], out["answer"]["text"])   # CONSISTENT Zoho

print(mem.recall("When is my dentist appointment?")["status"])   # ABSTAINED: nothing answers it`;

const pct = (x: number) => x.toFixed(3);

export default function EmbeddedPage() {
    const p = e.pkg;
    const numbers: React.ReactNode[][] = [
        ["Install size (Python packages, no torch)", `${p.environment_mb} MB`],
        ["Models, downloaded once on first use", `${p.models_download_mb} MB`],
        ["Start, after the first download", `${p.start_s} s`],
        ["Save one message (median)", `${p.store_ms_median} ms`],
        ["Recall (median)", `${p.recall_ms_median} ms`],
        ["LLM calls", "0"],
    ];
    const same: React.ReactNode[][] = [
        ["Right memory in the top 10 (recall@10)", pct(e.torch.recall10), pct(e.onnx.recall10)],
        [`Real questions wrongly declined (of ${e.torch.answerable})`, e.torch.wronglyDeclined, e.onnx.wronglyDeclined],
        [`Trick questions declined (of ${e.torch.trick})`, e.torch.trickDeclined, e.onnx.trickDeclined],
    ];
    return (
        <main>
            <Nav />
            <Section hero>
                <Eyebrow>Embedded mode</Eyebrow>
                <Headline as="h1">Recallic inside your app. No server.</Headline>
                <Lede className="mt-6 max-w-[720px]">
                    The same memory as the Recallic server, running in your own Python process: it keeps facts current, answers
                    &ldquo;as of&rdquo; questions and says when it doesn&rsquo;t know. No Docker, no vector database, no torch and
                    no LLM calls.
                </Lede>
                <div className="mt-8 max-w-[720px] space-y-4">
                    <CodeBlock label="Install" code={INSTALL} />
                    <CodeBlock label="Python" code={USAGE} />
                </div>
            </Section>

            <Section tone="cloud">
                <Eyebrow>Measured on a laptop</Eyebrow>
                <Headline>Small to install, fast to answer.</Headline>
                <Lede className="mt-5 max-w-[760px]">
                    Installed from PyPI into a fresh Python 3.11 environment on an Apple M-series Mac, without torch. The three small
                    models run on the CPU with ONNX Runtime; if torch is installed, Recallic uses it instead.
                </Lede>
                <div className="mt-8 max-w-[760px]">
                    <DataTable head={["", "Embedded mode"]} rows={numbers} />
                </div>
            </Section>

            <Section>
                <Eyebrow>Same answers as the server</Eyebrow>
                <Headline>Nothing is lost by leaving the server.</Headline>
                <Lede className="mt-5 max-w-[760px]">
                    The LoCoMo benchmark (development set) run twice: once with the server&rsquo;s torch models, once with the
                    ONNX models embedded mode downloads.
                </Lede>
                <div className="mt-8 max-w-[760px]">
                    <DataTable head={["", "Server (torch)", "Embedded (ONNX)"]} rows={same} />
                </div>
                <p className="mt-5 text-[13px] text-ink-3 max-w-[760px]">
                    The embedder and re-ranker are their authors&rsquo; own ONNX files; the answer-check reader is our export of
                    deepset&rsquo;s roberta-base-squad2 with the same weights. Every check:{" "}
                    <a className="text-accent underline" href={GH}>eval/results/embedded</a>.
                </p>
            </Section>

            <Section tone="cloud">
                <Eyebrow>Which one should you use?</Eyebrow>
                <div className="mt-6 grid gap-5 md:grid-cols-2">
                    {[
                        ["Embedded mode", "One Python app owns the memory: a script, a notebook, a desktop or command-line tool, a single-process agent. Nothing else to run or deploy."],
                        ["The server", "Several apps, processes or languages share the memory; you use MCP clients, the TypeScript SDK or an integration like LangChain or n8n; or you want API keys per user."],
                    ].map(([name, when]) => (
                        <div key={name} className="rounded-[24px] card-edge p-7">
                            <p className="type-eyebrow text-accent mb-2">Choose {name} if</p>
                            <p className="text-[16px] text-ink leading-relaxed">{when}</p>
                        </div>
                    ))}
                </div>
                <div className="mt-6 space-y-2 text-[14px] text-ink-2 max-w-[760px] leading-relaxed">
                    <p>Limits: Python 3.10 or newer; one process per data folder (for several, run the server).</p>
                    <p>
                        Licences: the <code>recallic</code> SDK is Apache-2.0; <code>recallic-engine</code>, which embedded mode installs,
                        is FSL-1.1-ALv2 like the server (free to use and self-host, not to offer as a competing service). Models:
                        bge-small-en-v1.5 (MIT), ms-marco-MiniLM-L-6-v2 (Apache-2.0), roberta-base-squad2 by deepset (CC BY 4.0).
                    </p>
                </div>
                <div className="mt-10 flex flex-wrap items-center gap-6">
                    <ButtonLink href="/sdk">Docs</ButtonLink>
                    <ButtonLink href="/compare" variant="link">Compare with Mem0 and Zep</ButtonLink>
                    <ButtonLink href="/benchmark" variant="link">All benchmarks</ButtonLink>
                </div>
            </Section>
            <Footer />
        </main>
    );
}
