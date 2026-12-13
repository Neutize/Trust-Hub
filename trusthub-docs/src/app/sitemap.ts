import type { MetadataRoute } from "next";
import { getAllPages } from "@/lib/docs";

export default function sitemap(): MetadataRoute.Sitemap {
  return getAllPages().map((p) => ({ url: `https://docs.universaltrusthub.com/docs/${p.slug}` }));
}
