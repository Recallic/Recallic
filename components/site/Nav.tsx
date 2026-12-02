"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

import { NAV_LINKS } from "./links";
import { GitHubMark, REPO, StarIcon } from "./GitHubButtons";

export { NAV_LINKS };

function Logo() {
    return (
        <Link href="/" className="flex items-center gap-2 text-ink" aria-label="Recallic home">
            <svg width="26" height="26" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M11.2 4.6C9.6 3.6 7.2 4 6.4 5.8C4.6 6 3.4 7.8 4 9.6C2.8 10.6 2.8 12.8 4.1 13.8C3.6 15.8 5 17.6 6.8 17.6C7.4 19.4 9.8 20.2 11.2 19ZM12.8 4.6C14.4 3.6 16.8 4 17.6 5.8C19.4 6 20.6 7.8 20 9.6C21.2 10.6 21.2 12.8 19.9 13.8C20.4 15.8 19 17.6 17.2 17.6C16.6 19.4 14.2 20.2 12.8 19Z"
                    stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
                <path d="M6.4 9.4C7.6 8.8 8.8 9.8 9.8 9.2M5.8 13.2C7.2 13.8 8.4 12.8 9.8 13.6M7.8 16.2C8.6 15.6 9.4 15.8 10 16.4M17.6 9.4C16.4 8.8 15.2 9.8 14.2 9.2M18.2 13.2C16.8 13.8 15.6 12.8 14.2 13.6M16.2 16.2C15.4 15.6 14.6 15.8 14 16.4"
                    stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" />
                <circle cx="12" cy="2.6" r="2" fill="#FF6B5B" />
            </svg>
            <span className="text-[17px] font-semibold tracking-tight">Recallic</span>
        </Link>
    );
}

export function Nav() {
    const pathname = usePathname();
    const [open, setOpen] = useState(false);
    return (
        // Floating: a rounded bar a little below the top edge, over a soft blur; the page shows around it.
        <header className="sticky top-0 z-50 px-3 pt-3 md:px-5 md:pt-4 pointer-events-none">
            <div className="pointer-events-auto mx-auto max-w-[1100px] rounded-[22px] nav-glass border border-white/[0.14] shadow-[0_10px_30px_-12px_rgba(0,0,0,0.55)]">
                <nav className="flex h-14 md:h-16 items-center justify-between px-5 md:px-7">
                    <Logo />
                    <ul className="hidden md:flex items-center gap-8">
                        {NAV_LINKS.map(l => (
                            <li key={l.href}>
                                <Link href={l.href}
                                    className={`text-[15px] transition-colors ${pathname === l.href ? "text-ink font-semibold" : "text-ink/75 hover:text-ink"}`}>
                                    {l.label}
                                </Link>
                            </li>
                        ))}
                    </ul>
                    <div className="hidden md:flex items-center gap-3">
                        <a href={REPO} target="_blank" rel="noopener noreferrer" data-track="github_star_click_nav"
                            className="inline-flex h-10 items-center gap-2 rounded-full border border-white/[0.18] px-4 text-[15px] text-ink/85 hover:text-ink hover:border-white/40 transition-colors">
                            <GitHubMark /> <StarIcon /> Star
                        </a>
                        <Link href="/sdk" className="inline-flex h-10 items-center rounded-full bg-cta px-5 text-[15px] font-semibold text-cta-ink hover:bg-cta-hover transition-colors">
                            Get started
                        </Link>
                    </div>
                    <div className="md:hidden flex items-center gap-1 -mr-2">
                    <a href={REPO} target="_blank" rel="noopener noreferrer" data-track="github_star_click_nav"
                        className="p-2 text-ink/85 hover:text-ink" aria-label="Star Recallic on GitHub">
                        <GitHubMark />
                    </a>
                    <button className="p-2 text-ink" aria-label="Menu" aria-expanded={open} onClick={() => setOpen(!open)}>
                        <svg width="22" height="22" viewBox="0 0 18 18" aria-hidden="true">
                            {open
                                ? <path d="M4 4l10 10M14 4L4 14" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
                                : <path d="M2 6h14M2 12h14" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />}
                        </svg>
                    </button>
                    </div>
                </nav>
                {open && (
                    <ul className="md:hidden border-t border-white/[0.07] px-5 pb-3">
                        {NAV_LINKS.map(l => (
                            <li key={l.href}>
                                <Link href={l.href} onClick={() => setOpen(false)}
                                    className="block py-3 text-[17px] font-semibold text-ink border-b border-white/[0.07] last:border-0">
                                    {l.label}
                                </Link>
                            </li>
                        ))}
                        <li>
                            <a href={REPO} target="_blank" rel="noopener noreferrer" data-track="github_star_click_nav"
                                onClick={() => setOpen(false)}
                                className="flex items-center gap-2 py-3 text-[17px] font-semibold text-ink border-b border-white/[0.07]">
                                <GitHubMark /> <StarIcon /> Star on GitHub
                            </a>
                        </li>
                        <li className="pt-3">
                            <Link href="/sdk" onClick={() => setOpen(false)}
                                className="flex h-11 items-center justify-center rounded-full bg-cta text-[16px] font-semibold text-cta-ink">
                                Get started
                            </Link>
                        </li>
                    </ul>
                )}
            </div>
        </header>
    );
}
