/* The blog's post list (no file access, so client components such as the footer can import it). Bodies and the
   rest are in lib/blog.ts. A post with `devto: null` is a draft: not built, listed or linked in production. */
export interface Post {
    slug: string;
    title: string;
    description: string;
    date: string;          // ISO date of first publication
    devto: string | null;  // the dev.to URL; null = draft
    file: string;          // Markdown body, relative to the repo root
}

export const POSTS: Post[] = [
    {
        slug: "agent-memory-without-an-llm",
        title: "Agent memory without an LLM: testing it against Mem0 and Zep on facts that change",
        description: "Recallic saves and searches agent memory without calling an LLM. Tested against Mem0 and Zep's Graphiti " +
            "on facts that change over time, including the first runs where it lost and what changed.",
        date: "2026-12-08",
        devto: "https://dev.to/ayishikd/agent-memory-without-an-llm-testing-it-against-mem0-and-zep-on-facts-that-change-4l4j",
        file: "docs/blog/agent-memory-without-an-llm.md",
    },
];

/** Whether any post is published (the footer and sitemap link the blog only then). */
export const BLOG_LIVE = POSTS.some((p) => p.devto);
