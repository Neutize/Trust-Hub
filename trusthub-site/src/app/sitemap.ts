import type { MetadataRoute } from "next";
import { guides } from "@/lib/guides";
import { SITE_URL } from "@/lib/site";

export default function sitemap(): MetadataRoute.Sitemap {
  return [
    { url: SITE_URL },
    { url: `${SITE_URL}/try` },
    { url: `${SITE_URL}/tests`, lastModified: "2026-12-13" },
    { url: `${SITE_URL}/guides` },
    { url: `${SITE_URL}/contact` },
    ...guides.map((g) => ({ url: `${SITE_URL}/guides/${g.slug}`, lastModified: g.updated })),
  ];
}
