import type { Metadata } from "next";
import { Guilloche } from "@/components/guilloche";
import { JsonLd } from "@/components/json-ld";
import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";
import { CONTACT_EMAIL, SALES_MAILTO, SDK_MAILTO } from "@/lib/contact";
import { guides } from "@/lib/guides";
import { audiences, faqs, groups, news, steps } from "@/lib/home";
import { CONSOLE_URL, DOCS_URL, SITE_NAME, SITE_SUMMARY, SITE_URL } from "@/lib/site";

export const metadata: Metadata = { alternates: { canonical: "/" } };

const BILLING = `${CONSOLE_URL}/dashboard/billing`;

const plans = [
  {
    name: "Community", price: "Free", per: "", text: "For individual developers", main: false,
    items: ["25 agent IDs", "1,000 API requests a day", "Trust ledger and audit chain", "Python SDK and CLI, on request"],
    cta: "Start free", href: BILLING,
  },
  {
    name: "Pro", price: "$99", per: " a month", text: "For teams building AI agent systems", main: true,
    items: ["14-day free trial", "500 agent IDs", "50,000 API requests a day", "ADR quarantine, AARTS, Beacon and Skill ID", "Federation", "Audit export", "RWA Governance, 14-day trial"],
    cta: "Start free trial", href: BILLING,
  },
  {
    name: "Enterprise", price: "By quote", per: "", text: "For governments and larger organizations", main: false,
    items: ["10,000 agent IDs", "500,000 API requests a day", "Self-hosted deployment option", "Custom integrations", "Priority support"],
    cta: "Talk to us", href: SALES_MAILTO,
  },
];

const organization = { "@id": `${SITE_URL}/#organization` };
const structuredData = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Organization", ...organization, name: SITE_NAME, alternateName: "Trust Hub",
      url: SITE_URL, description: SITE_SUMMARY,
      contactPoint: { "@type": "ContactPoint", contactType: "sales", email: CONTACT_EMAIL },
    },
    { "@type": "WebSite", "@id": `${SITE_URL}/#website`, name: SITE_NAME, url: SITE_URL, publisher: organization },
    {
      "@type": "SoftwareApplication", name: SITE_NAME, url: SITE_URL, description: SITE_SUMMARY,
      applicationCategory: "SecurityApplication", operatingSystem: "Web", publisher: organization,
      offers: [
        { "@type": "Offer", name: "Community", price: "0", priceCurrency: "USD" },
        { "@type": "Offer", name: "Pro, monthly", price: "99", priceCurrency: "USD" },
      ],
    },
    {
      "@type": "FAQPage",
      mainEntity: faqs.map((f) => ({ "@type": "Question", name: f.q, acceptedAnswer: { "@type": "Answer", text: f.a } })),
    },
  ],
};

const code = `from trusthub import TrustAgent

agent = TrustAgent.create(
    org="acme",
    entity_type="agent",
    security_level=3,  # ML-DSA-65
)

signed = agent.sign_message(b"Approve invoice 1042")
print(agent.did)  # did:trusthub:acme:...`;

export default function Home() {
  return (
    <>
      <JsonLd data={structuredData} />
      <Navbar />
      <main>
        <section className="cover hero">
          <Guilloche />
          <div className="wrap">
            <div>
              <h1>Know every AI agent, and prove what it did</h1>
              <p className="lead soft" style={{ margin: "22px 0 30px" }}>
                Give each AI agent its own ID, check its actions against your policy, and keep a
                record that shows if anyone changes it.
              </p>
              <Actions />
            </div>
            <AgentCard />
          </div>
        </section>

        <section className="band">
          <div className="wrap split">
            <h2>What Universal Trust Hub does</h2>
            <div>
              <p className="lead">{SITE_SUMMARY}</p>
              <p className="soft" style={{ marginTop: 16, maxWidth: "62ch" }}>
                Agents now read files, call tools and send messages with little supervision. When they
                share one API key, nobody can say afterwards which agent acted or who allowed it. Trust
                Hub is built to answer both questions.
              </p>
            </div>
          </div>
        </section>

        <section className="band" id="how" style={{ paddingTop: 0 }}>
          <div className="wrap">
            <h2 style={{ marginBottom: 44 }}>How it works</h2>
            <ol className="steps">
              {steps.map((s) => (
                <li key={s.title}>
                  <h3>{s.title}</h3>
                  <p className="soft" style={{ marginTop: 8 }}>{s.text}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section className="band tint" id="new">
          <div className="wrap">
            <h2 style={{ marginBottom: 34 }}>New in December 2026</h2>
            <Columns items={news} />
            <div className="status" style={{ marginTop: 40 }}>
              <h3>In development: Trust Vault</h3>
              <p className="soft" style={{ marginTop: 8, maxWidth: "78ch" }}>
                Trust Vault is being designed to replace the sensitive details it detects, such as names
                and account numbers, with random stand-ins before a prompt reaches an outside AI model.
                It is not available yet. <a className="link" href={SALES_MAILTO}>Ask to hear when it is</a>.
              </p>
            </div>
          </div>
        </section>

        <section className="band" id="products">
          <div className="wrap">
            <h2>Twelve products on one platform</h2>
            <p className="soft lead" style={{ margin: "14px 0 44px" }}>
              Start with identity and policy, then add the rest when you need it.
            </p>
            <div className="groups">
              {groups.map((g) => (
                <div key={g.title}>
                  <h3>{g.title}</h3>
                  <ul>
                    {g.products.map((p) => (
                      <li key={p.name}>
                        <a className="link" href={`${DOCS_URL}/docs/${p.doc}`}>{p.name}</a>
                        <span className="soft">{p.text}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="band tint">
          <div className="wrap">
            <h2 style={{ marginBottom: 34 }}>Who it is for</h2>
            <Columns items={audiences} />
          </div>
        </section>

        <section className="band">
          <div className="wrap split">
            <div>
              <h2>An agent with an ID, in a few lines of Python</h2>
              <p className="soft" style={{ margin: "16px 0 20px" }}>
                The SDK is licensed under Apache 2.0 and available on request.
              </p>
              <a className="link" href={SDK_MAILTO}>Request the SDK</a>
            </div>
            <pre><code>{code}</code></pre>
          </div>
        </section>

        <section className="band tint" id="security">
          <div className="wrap split">
            <h2>What our security does, and does not, cover today</h2>
            <div>
              <p className="lead">
                Signatures use ML-DSA and key exchange uses ML-KEM, the post-quantum algorithms NIST
                standardized in FIPS 204 and FIPS 203.
              </p>
              <p style={{ marginTop: 16, maxWidth: "64ch" }}>
                The implementations we use are open source, and their authors describe them as
                educational. They are not FIPS 140-3 validated, so do not rely on them yet to protect
                sensitive production data.
              </p>
              <p style={{ marginTop: 16 }}>
                <a className="link" href={`${DOCS_URL}/docs/security-model`}>Read the security model</a>
              </p>
            </div>
          </div>
        </section>

        <section className="band" id="pricing">
          <div className="wrap">
            <h2 style={{ marginBottom: 34 }}>Pricing</h2>
            <div className="plans">
              {plans.map((p) => (
                <div key={p.name} className={p.main ? "main" : undefined}>
                  <h3>{p.name}</h3>
                  <p className="price">
                    {p.price}
                    <span style={{ fontSize: "1rem", fontWeight: 500, letterSpacing: 0 }}>{p.per}</span>
                  </p>
                  <p className="soft" style={{ marginTop: 6 }}>{p.text}</p>
                  <ul>{p.items.map((i) => <li key={i}>{i}</li>)}</ul>
                  <a className={p.main ? "btn" : "btn plain"} href={p.href}>{p.cta}</a>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="band faq" id="faq" style={{ paddingTop: 0 }}>
          <div className="wrap split">
            <h2>Common questions</h2>
            <div>
              {faqs.map((f, i) => (
                <details key={f.q} open={i === 0}>
                  <summary>{f.q}</summary>
                  <p className="soft">{f.a}</p>
                </details>
              ))}
            </div>
          </div>
        </section>

        <section className="band tint">
          <div className="wrap">
            <h2 style={{ marginBottom: 34 }}>Guides</h2>
            <div className="three">
              {guides.map((g) => (
                <div key={g.slug}>
                  <h3><a className="link" href={`/guides/${g.slug}`}>{g.title}</a></h3>
                  <p className="soft" style={{ marginTop: 8 }}>{g.answer}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="band cover">
          <div className="wrap" style={{ display: "flex", flexWrap: "wrap", gap: 28, alignItems: "center", justifyContent: "space-between" }}>
            <h2>Give your first agent an ID</h2>
            <Actions />
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}

function Actions() {
  return (
    <div style={{ display: "flex", flexWrap: "wrap", gap: 12 }}>
      <a className="btn" href={BILLING}>Start free</a>
      <a className="btn plain" href={SALES_MAILTO}>Talk to us</a>
    </div>
  );
}

function Columns({ items }: { items: { title: string; text: string }[] }) {
  return (
    <div className="three">
      {items.map((i) => (
        <div key={i.title}>
          <h3>{i.title}</h3>
          <p className="soft" style={{ marginTop: 8 }}>{i.text}</p>
        </div>
      ))}
    </div>
  );
}

function AgentCard() {
  return (
    <figure>
      <div className="card">
        <Guilloche />
        <header>AI agent ID <span>Issued by City of Example</span></header>
        <div className="who">
          <svg className="face" viewBox="0 0 92 112" aria-hidden="true">
            <path d="M0 112c4-27 20-38 46-38s42 11 46 38z" fill="#8a3550" />
            <rect x="22" y="26" width="48" height="42" rx="13" fill="#f7ebee" />
            <rect x="29" y="36" width="34" height="17" rx="8.5" fill="#3d0a1c" />
            <circle cx="38" cy="44.5" r="3.5" fill="#fff" />
            <circle cx="54" cy="44.5" r="3.5" fill="#fff" />
            <path d="M46 26V15" stroke="#f7ebee" strokeWidth="3" />
            <circle cx="46" cy="13" r="4" fill="#f7ebee" />
          </svg>
          <dl>
            <div><dt>Name</dt><dd>Benefits intake helper</dd></div>
            <div><dt>Status</dt><dd>Active</dd></div>
            <div><dt>Responsible person</dt><dd>Intake supervisor</dd></div>
            <div><dt>Signing key</dt><dd>ML-DSA-65</dd></div>
          </dl>
        </div>
        <ol>
          <li><span>Read application 2047</span><span className="yes">Allowed</span></li>
          <li><span>Draft a reply to the applicant</span><span className="yes">Allowed</span></li>
          <li><span>Change the payment account</span><span className="no">Refused</span></li>
        </ol>
        <div className="mrz">did:trusthub:city-of-example:7Hj3kQm9TvX2bWcLr5NpYs8DfGa4Ze6U</div>
      </div>
      <figcaption className="note soft">Example only. The agent, the city and the actions are made up.</figcaption>
    </figure>
  );
}
