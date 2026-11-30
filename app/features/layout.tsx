import type { Metadata } from "next";

const DESCRIPTION = "How Recallic works: one real session from store to recall, facts that stay current, one memory for every agent, privacy, memory tests and code.";

export const metadata: Metadata = {
    title: "Features",
    description: DESCRIPTION,
    alternates: { canonical: "/features" },
    openGraph: { title: "Features · Recallic", description: DESCRIPTION, url: "/features", images: ["/opengraph-image.png"] },
    twitter: { card: "summary_large_image", title: "Features · Recallic", description: DESCRIPTION, images: ["/twitter-image.png"] },
};

export default function Layout({ children }: { children: React.ReactNode }) {
    return children;
}
