/* Blog posts (recallic.com/blog). Each post is a Markdown file in docs/blog/ and is first published on dev.to:
   its page here points search engines to the dev.to copy (canonical), so the two do not compete.
   A post goes live on the site only once `devto` holds its dev.to link; until then it is a draft that only
   `next dev` shows (not built, listed or put in the sitemap). */
import fs from "node:fs";
import path from "node:path";
import { POSTS, type Post } from "./posts";

export type { Post };

const showDrafts = process.env.NODE_ENV === "development";

/** Posts to build and list: published ones, plus drafts under `next dev`. Newest first. */
export function posts(): Post[] {
    return POSTS.filter((p) => p.devto || showDrafts).sort((a, b) => b.date.localeCompare(a.date));
}

export function post(slug: string): Post | undefined {
    return posts().find((p) => p.slug === slug);
}

export function postBody(p: Post): string {
    return fs.readFileSync(path.join(process.cwd(), p.file), "utf8");
}

export function formatDate(iso: string): string {
    return new Date(`${iso}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
}
