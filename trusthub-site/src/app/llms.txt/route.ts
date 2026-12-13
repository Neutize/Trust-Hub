import { CONTACT_EMAIL } from "@/lib/contact";
import { guides } from "@/lib/guides";
import { faqs, groups } from "@/lib/home";
import { agentTests } from "@/lib/results";
import { CONSOLE_URL, DOCS_URL, REPO_URL, SITE_NAME, SITE_SUMMARY, SITE_URL } from "@/lib/site";

export const dynamic = "force-static";

/** A plain-text summary for AI tools that look for one, built from the same copy as the site. */
export function GET() {
  const text = [
    `# ${SITE_NAME}`,
    `> ${SITE_SUMMARY}`,
    "## Products",
    groups.flatMap((g) => g.products).map((p) => `- [${p.name}](${DOCS_URL}/docs/${p.doc}): ${p.text}`).join("\n"),
    "## Questions",
    faqs.map((f) => `### ${f.q}\n${f.a}`).join("\n\n"),
    "## Test results",
    agentTests.map((t) => `- ${t.what}: ${t.without} without Trust Hub, ${t.withHub} with it`).join("\n") + `\n\nOur own small-scale test, not an independent audit. [Method, misses and limits](${SITE_URL}/tests)`,
    "## Guides",
    guides.map((g) => `- [${g.title}](${SITE_URL}/guides/${g.slug}): ${g.answer}`).join("\n"),
    "## Links",
    `- [Documentation](${DOCS_URL})\n- [Code](${REPO_URL})\n- [Console](${CONSOLE_URL})\n- Contact: ${CONTACT_EMAIL}`,
  ].join("\n\n");
  return new Response(`${text}\n`, { headers: { "content-type": "text/plain; charset=utf-8" } });
}
