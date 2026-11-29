import type { Metadata } from "next";

const DESCRIPTION = "Recallic is free to self-host. Recallic Pro (shared team memory, roles, audit log) and Recallic Cloud (hosted) are planned: join the waitlist.";

export const metadata: Metadata = {
    title: "Pro and Cloud",
    description: DESCRIPTION,
    alternates: { canonical: "/pricing" },
    openGraph: { title: "Pro and Cloud · Recallic", description: DESCRIPTION, url: "/pricing", images: ["/opengraph-image.png"] },
    twitter: { card: "summary_large_image", title: "Pro and Cloud · Recallic", description: DESCRIPTION, images: ["/twitter-image.png"] },
};

export default function Layout({ children }: { children: React.ReactNode }) {
    return children;
}
