"use client";

// Website analytics (PostHog), cookieless: no cookies or browser storage, no session recordings, no personal
// profiles; unique visitors are counted per day by PostHog's server-side hash ("Cookieless server hash mode" must
// be on in the PostHog project). Off unless NEXT_PUBLIC_POSTHOG_KEY is set at build time (Vercel env vars).
// Honours Do Not Track. Page views follow client-side navigation; clicks are captured automatically, and links and
// buttons marked data-track="name" are sent as named events.
import { useEffect } from "react";
import posthog from "posthog-js";

const KEY = process.env.NEXT_PUBLIC_POSTHOG_KEY;
const HOST = process.env.NEXT_PUBLIC_POSTHOG_HOST || "https://eu.i.posthog.com";
const PRODUCTION_HOSTS = new Set(["www.recallic.com", "recallic.com"]);

export default function Analytics() {
    useEffect(() => {
        if (!KEY || posthog.__loaded) return;
        // only the real site counts: not Vercel preview deployments, the old recallix.vercel.app, or local builds
        if (!PRODUCTION_HOSTS.has(window.location.hostname)) return;
        posthog.init(KEY, {
            api_host: HOST,
            cookieless_mode: "always",
            persistence: "memory",
            person_profiles: "never",
            disable_session_recording: true,
            disable_surveys: true,
            capture_pageview: "history_change",
            capture_pageleave: true,
            autocapture: true,
            respect_dnt: true,
        });
        const onClick = (e: MouseEvent) => {
            const el = (e.target as HTMLElement | null)?.closest<HTMLElement>("[data-track]");
            if (el) posthog.capture(el.dataset.track as string, { href: el.getAttribute("href") || undefined,
                                                                 label: el.dataset.trackLabel || undefined });
        };
        document.addEventListener("click", onClick, { capture: true });
        return () => document.removeEventListener("click", onClick, { capture: true });
    }, []);
    return null;
}
