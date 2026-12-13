import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/site";

/** Open to every crawler, including the ones behind ChatGPT, Perplexity, Claude and Gemini. */
export default function robots(): MetadataRoute.Robots {
  return { rules: { userAgent: "*", allow: "/" }, sitemap: `${SITE_URL}/sitemap.xml` };
}
