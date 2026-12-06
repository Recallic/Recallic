import type { MetadataRoute } from "next";
import { INTEGRATIONS } from "@/lib/integrations";
import { BLOG_LIVE } from "@/lib/posts";

export const dynamic = "force-static";  // the site is a static export

const PAGES = ["", "/features", "/demo", "/sdk", "/integrations", ...INTEGRATIONS.map((i) => `/integrations/${i.slug}`),
    "/benchmark", "/compare", "/embedded", "/architecture", "/flow-control", "/roadmap",
    // the blog index only: each post's canonical copy is on dev.to, so its page here is not listed
    ...(BLOG_LIVE ? ["/blog"] : [])];

export default function sitemap(): MetadataRoute.Sitemap {
    return PAGES.map((p) => ({ url: `https://www.recallic.com${p}`, changeFrequency: "weekly", priority: p === "" ? 1 : 0.7 }));
}
