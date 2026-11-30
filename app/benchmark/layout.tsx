import type { Metadata } from "next";

export const metadata: Metadata = {
    title: "Benchmarks",
    description: "Held-out results on LoCoMo and LongMemEval, and a same-questions comparison with Mem0.",
    alternates: { canonical: "/benchmark" },
    openGraph: { title: "Benchmarks · Recallic", description: "Held-out results on LoCoMo and LongMemEval, and a same-questions comparison with Mem0.", url: "/benchmark", images: ["/opengraph-image.png"] },
    twitter: { card: "summary_large_image", title: "Benchmarks · Recallic", description: "Held-out results on LoCoMo and LongMemEval, and a same-questions comparison with Mem0.", images: ["/twitter-image.png"] },
};

export default function Layout({ children }: { children: React.ReactNode }) {
    return children;
}
