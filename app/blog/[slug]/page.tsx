import type { Metadata } from "next";
import { notFound } from "next/navigation";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import { Nav } from "@/components/site/Nav";
import { Footer } from "@/components/site/Footer";
import { ButtonLink, Eyebrow, Section } from "@/components/site/ui";
import { formatDate, post, postBody, posts } from "@/lib/blog";

export const dynamicParams = false;  // only the posts listed in lib/blog.ts

export function generateStaticParams() {
    // a static export needs at least one path: while nothing is published, a placeholder that renders the 404 page
    // (drafts are never built for production, so their text cannot leak)
    const list = posts();
    return list.length ? list.map((p) => ({ slug: p.slug })) : [{ slug: "none" }];
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
    const p = post((await params).slug);
    if (!p) return {};
    return {
        title: p.title,
        description: p.description,
        // first published on dev.to: search engines index that copy
        alternates: { canonical: p.devto ?? `/blog/${p.slug}` },
        robots: p.devto ? undefined : { index: false, follow: false },
        openGraph: { type: "article", title: p.title, description: p.description, url: `/blog/${p.slug}`,
                     publishedTime: p.date, images: ["/opengraph-image.png"] },
        twitter: { card: "summary_large_image", title: p.title, description: p.description, images: ["/twitter-image.png"] },
    };
}

// The article's Markdown in the site's type styles (rendered at build time; no client JavaScript)
const MD: Components = {
    h2: ({ children }) => <h2 className="mt-14 mb-4 text-[26px] md:text-[30px] font-medium leading-tight tracking-tight text-ink">{children}</h2>,
    h3: ({ children }) => <h3 className="mt-10 mb-3 text-[20px] font-medium leading-snug text-ink">{children}</h3>,
    p: ({ children }) => <p className="my-5 text-[17px] leading-[1.7] text-ink">{children}</p>,
    ul: ({ children }) => <ul className="my-5 list-disc pl-6 space-y-2 text-[17px] leading-[1.7] text-ink">{children}</ul>,
    ol: ({ children }) => <ol className="my-5 list-decimal pl-6 space-y-2 text-[17px] leading-[1.7] text-ink">{children}</ol>,
    a: ({ href, children }) => {
        const external = !!href && /^https?:/.test(href) && !href.startsWith("https://www.recallic.com");
        return <a href={href} className="text-accent underline [overflow-wrap:anywhere]"
                  {...(external ? { target: "_blank", rel: "noopener" } : {})}>{children}</a>;
    },
    blockquote: ({ children }) => <blockquote className="my-6 border-l-2 border-line pl-5 text-ink-2">{children}</blockquote>,
    hr: () => <hr className="my-12 border-line" />,
    // eslint-disable-next-line @next/next/no-img-element -- static diagrams from public/blog, shown at full width
    img: ({ src, alt }) => <img src={typeof src === "string" ? src : undefined} alt={alt ?? ""} loading="lazy"
                                className="my-8 w-full h-auto rounded-[20px] border border-line" />,
    pre: ({ children }) => (
        <pre className="tone-navy my-6 rounded-[20px] bg-code border border-white/10 p-5 text-[13px] leading-relaxed text-ink whitespace-pre-wrap [overflow-wrap:anywhere] [&_code]:bg-transparent [&_code]:p-0 [&_code]:rounded-none [&_code]:text-[1em]">
            {children}
        </pre>
    ),
    code: ({ className, children }) => className
        ? <code className={className}>{children}</code>                                  // inside a fenced block
        : <code className="rounded bg-card text-ink px-1.5 py-0.5 text-[0.9em] [overflow-wrap:anywhere]">{children}</code>,
    table: ({ children }) => (
        <div className="my-6 overflow-x-auto rounded-[20px] card-edge">
            <table className="w-full text-[14px]">{children}</table>
        </div>
    ),
    th: ({ children }) => <th className="text-left font-medium text-ink-2 px-4 py-3 border-b border-line align-bottom">{children}</th>,
    td: ({ children }) => <td className="px-4 py-3 border-b border-line align-top text-ink tabular-nums">{children}</td>,
};

export default async function BlogPost({ params }: { params: Promise<{ slug: string }> }) {
    const p = post((await params).slug);
    if (!p) notFound();
    return (
        <main>
            <Nav />
            <Section hero>
                <Eyebrow>Blog · {formatDate(p.date)}</Eyebrow>
                <h1 className="max-w-[820px] text-[34px] md:text-[48px] font-medium leading-[1.1] tracking-tight text-ink">{p.title}</h1>
                {p.devto
                    ? <p className="mt-6 text-[15px] text-ink-2">First published on <a className="underline" href={p.devto}>dev.to</a>.</p>
                    : <p className="mt-6 text-[15px] text-ink-2">Draft: not published yet (only shown by <code>next dev</code>).</p>}
            </Section>
            <Section>
                <article className="max-w-[760px]">
                    <ReactMarkdown remarkPlugins={[remarkGfm]} components={MD}>{postBody(p)}</ReactMarkdown>
                </article>
                <div className="mt-12 flex flex-wrap gap-6">
                    <ButtonLink href="/compare" variant="link">Every number in the comparison</ButtonLink>
                    <ButtonLink href="/blog" variant="link">All posts</ButtonLink>
                </div>
            </Section>
            <Footer />
        </main>
    );
}
