/* Site navigation, shared by the nav bar (a client component) and the footer (rendered on the server).
   The top bar keeps what a first-time visitor needs; deeper pages are one click away in the footer. */
export const NAV_LINKS = [
    { href: "/features", label: "Features" },
    { href: "/integrations", label: "Integrations" },
    { href: "/benchmark", label: "Benchmarks" },
    { href: "/sdk", label: "Docs" },
    { href: "/demo", label: "Try it" },
];

export const FOOTER_LINKS = [
    ...NAV_LINKS,
    { href: "/compare", label: "Compare" },
    { href: "/embedded", label: "Embedded mode" },
    { href: "/flow-control", label: "How it works" },
    { href: "/architecture", label: "Architecture" },
    { href: "/roadmap", label: "Roadmap" },
    { href: "/observability", label: "Dashboard" },
    ...(process.env.NEXT_PUBLIC_BLOG_LIVE ? [{ href: "/blog", label: "Blog" }] : []),  // set in next.config.ts
];
