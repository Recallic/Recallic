import type { NextConfig } from "next";
import { POSTS } from "./lib/posts";

// Static export, deployed by Vercel (https://www.recallic.com) on every push to main.
const nextConfig: NextConfig = {
  output: "export",
  images: {
    unoptimized: true,
  },
  // the footer links the blog once a post is published; passed as a flag so no post titles reach client bundles
  env: { NEXT_PUBLIC_BLOG_LIVE: POSTS.some((p) => p.devto) ? "1" : "" },
};

export default nextConfig;
