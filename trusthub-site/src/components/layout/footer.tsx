import { CONTACT_EMAIL, contactUrl } from "@/lib/contact";
import { guides } from "@/lib/guides";
import { CONSOLE_URL, DOCS_URL, REPO_URL, SITE_NAME, SITE_SUMMARY } from "@/lib/site";

const columns = [
  {
    title: "Product",
    links: [
      ["Console", CONSOLE_URL],
      ["Pricing", "/#pricing"],
      ["Trust Bot", "/try"],
      ["Test results", "/tests"],
      ["Security model", `${DOCS_URL}/docs/security-model`],
      ["Architecture", `${DOCS_URL}/docs/architecture-overview`],
      ["Changelog", `${DOCS_URL}/docs/changelog`],
    ],
  },
  {
    title: "Learn",
    links: [
      ...guides.map((g) => [g.title, `/guides/${g.slug}`]),
      ["Quickstart", `${DOCS_URL}/docs/quickstart`],
      ["LangChain", `${DOCS_URL}/docs/langchain-integration`],
    ],
  },
  {
    title: "Contact",
    links: [
      ["Talk to us", contactUrl("plan")],
      ["Code on GitHub", REPO_URL],
      ["Help with the SDK", contactUrl("sdk")],
      ["Report an issue", contactUrl("problem")],
      [CONTACT_EMAIL, contactUrl("other")],
    ],
  },
];

export function Footer() {
  return (
    <footer className="foot">
      <div className="wrap" style={{ paddingBlock: 56 }}>
        <div className="cols">
          <div>
            <h3>{SITE_NAME}</h3>
            <p style={{ maxWidth: "34ch" }}>{SITE_SUMMARY}</p>
          </div>
          {columns.map((c) => (
            <div key={c.title}>
              <h3>{c.title}</h3>
              <ul>
                {c.links.map(([label, href]) => (
                  <li key={label}><a href={href}>{label}</a></li>
                ))}
              </ul>
            </div>
          ))}
        </div>
        <p style={{ marginTop: 44 }}>&copy; {new Date().getFullYear()} {SITE_NAME}</p>
      </div>
    </footer>
  );
}
