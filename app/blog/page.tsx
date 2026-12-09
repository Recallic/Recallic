import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/site/Nav";
import { Footer } from "@/components/site/Footer";
import { Eyebrow, Headline, Lede, Section } from "@/components/site/ui";
import { formatDate, posts } from "@/lib/blog";

const DESCRIPTION = "Writing about Recallic: how it works, how it is tested, and what the tests showed.";

export const metadata: Metadata = {
    title: "Blog",
    description: DESCRIPTION,
    alternates: { canonical: "/blog" },
    openGraph: { title: "Blog · Recallic", description: DESCRIPTION, url: "/blog", images: ["/opengraph-image.png"] },
    // not indexed while there is nothing published yet
    robots: posts().length ? undefined : { index: false, follow: true },
};

export default function BlogIndex() {
    const list = posts();
    return (
        <main>
            <Nav />
            <Section hero>
                <Eyebrow>Blog</Eyebrow>
                <Headline as="h1">Notes from building Recallic</Headline>
                <Lede className="mt-6">{DESCRIPTION}</Lede>
            </Section>
            <Section tone="cloud">
                {list.length === 0 ? (
                    <p className="text-[16px] text-ink-2">The first post is on its way.</p>
                ) : (
                    <ul className="space-y-4 max-w-[760px]">
                        {list.map((p) => (
                            <li key={p.slug}>
                                <Link href={`/blog/${p.slug}`} className="block rounded-[20px] card-edge p-6 transition-colors hover:bg-card">
                                    <p className="type-caption text-ink-3">{formatDate(p.date)}{!p.devto && " · draft"}</p>
                                    <h2 className="mt-2 text-[20px] font-medium leading-snug text-ink">{p.title}</h2>
                                    <p className="mt-2 text-[15px] leading-relaxed text-ink-2">{p.description}</p>
                                </Link>
                            </li>
                        ))}
                    </ul>
                )}
            </Section>
            <Footer />
        </main>
    );
}
