import { Nav } from "@/components/site/Nav";
import { Footer } from "@/components/site/Footer";
import { PricingSection } from "@/components/site/Pricing";
import { PlainNumbers } from "@/components/site/PlainNumbers";
import { WhyBetter } from "@/components/site/WhyBetter";
import { ButtonLink, Headline, Lede, Reveal, Section } from "@/components/site/ui";
import { MemoryField } from "@/components/site/story";
import { ListedOn } from "@/components/site/ListedOn";
import { GitHubButtons } from "@/components/site/GitHubButtons";

/* The home page, short on purpose: what it is, how it compares, why it is better, Pro and Cloud.
   Everything else (the film, the walk-through, privacy, code) is on /features. Every number is read from eval/results. */

export default function HomePage() {
    return (
        <main>
            <Nav />

            {/* What it is */}
            <Section hero className="text-center" backdrop={<MemoryField />}>
                <Reveal from="fade"><p className="mb-3 text-[17px] font-semibold text-ink-2">Recallic</p></Reveal>
                <Headline as="h1">
                    <Reveal as="span" delay={0.08}>Memory for AI agents.</Reveal>
                    <Reveal as="span" delay={0.22} className="text-sheen">Without the guesswork.</Reveal>
                </Headline>
                <Reveal delay={0.36}>
                    <Lede className="mx-auto mt-5 max-w-[600px]">
                        AI assistants forget everything between chats. Recallic remembers what each user told them, keeps
                        those facts up to date, and says “I don’t know” instead of making things up. It runs on your own
                        server, with no AI bill for memory.
                    </Lede>
                </Reveal>
                <Reveal delay={0.48}>
                    <div className="mt-8 flex flex-wrap items-center justify-center gap-6">
                        <ButtonLink href="/sdk">Get started</ButtonLink>
                        <ButtonLink href="/demo" variant="link">Try it in your browser</ButtonLink>
                        <ButtonLink href="/features" variant="link">See how it works</ButtonLink>
                    </div>
                </Reveal>
                <Reveal delay={0.56}>
                    <GitHubButtons className="mt-6" />
                </Reveal>
                <Reveal delay={0.64}>
                    <ListedOn className="mt-6" />
                </Reveal>
                <Reveal delay={0.72}>
                    <p className="mt-3 text-[14px] text-ink-2">
                        Building an agent and want help setting up its memory?{" "}
                        <a href="https://github.com/Recallic/Recallic/discussions" target="_blank" rel="noopener noreferrer"
                           className="font-medium text-ink underline-offset-4 hover:text-accent hover:underline">Start a discussion</a>{" "}
                        or write to{" "}
                        <a href="mailto:hello@recallic.com"
                           className="font-medium text-ink underline-offset-4 hover:text-accent hover:underline">hello@recallic.com</a>.
                        Early teams get free hands-on setup help.
                    </p>
                </Reveal>
            </Section>

            {/* How it compares, in plain numbers */}
            <PlainNumbers />

            {/* Why it is better */}
            <WhyBetter />

            {/* Pro and Cloud waitlist */}
            <PricingSection />

            <Footer />
        </main>
    );
}
