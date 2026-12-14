import type { Metadata } from "next";
import { AgentTests } from "@/components/agent-tests";
import { Guilloche } from "@/components/guilloche";
import { JsonLd } from "@/components/json-ld";
import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";
import { SensitiveTypes } from "@/components/sensitive-types";
import { CONTACT_EMAIL, contactUrl } from "@/lib/contact";
import { guides } from "@/lib/guides";
import { audiences, faqs, groups, news, steps } from "@/lib/home";
import { agentTests } from "@/lib/results";
import { CONSOLE_URL, DOCS_URL, REPO_URL, SITE_NAME, SITE_SUMMARY, SITE_URL } from "@/lib/site";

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
    items: ["14-day free trial", "500 agent IDs", "50,000 API requests a day", "Threat detection, AARTS, Beacon and Skill ID", "Federation", "Audit export", "RWA Governance, 14-day trial"],
    cta: "Start free trial", href: BILLING,
  },
  {
    name: "Enterprise", price: "By quote", per: "", text: "For governments and larger organizations", main: false,
    items: ["10,000 agent IDs", "500,000 API requests a day", "Help running it on your own servers", "Custom integrations", "Priority support"],
    cta: "Talk to us", href: contactUrl("plan"),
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
              <h1>Control what AI agents can see and do</h1>
              <p className="lead soft" style={{ margin: "22px 0 30px" }}>
                Hide private details before they reach the model. Check each action against your
                policy. Keep a record that shows if anyone changes it.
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

        <section className="band tint" id="trust-vault">
          <div className="wrap">
            <h2>The model does the work without seeing the private details</h2>
            <p className="soft lead" style={{ margin: "14px 0 34px" }}>
              Trust Vault swaps the sensitive values it finds for random codes before the prompt
              leaves your systems, then puts them back for people who are allowed to see them.
            </p>
            <div className="swap">
              <Message title="What your staff write">
                Pt seen by Dr. <mark>Alan Reyes</mark>, MRN <mark>A-883120</mark>. Follow up in two
                weeks, call <mark>(704) 555-0186</mark>.
              </Message>
              <Message title="What the AI model receives">
                Pt seen by Dr. <code>[PERSON_BDD607]</code>, MRN <code>[MRN_486636]</code>. Follow up
                in two weeks, call <code>[PHONE_963AF6]</code>.
              </Message>
            </div>
            <h3 style={{ margin: "40px 0 6px" }}>What it hides, measured on documents it had never seen</h3>
            <SensitiveTypes />
            <p style={{ marginTop: 24, maxWidth: "74ch" }}>
              An AI agent can never turn a code back into the real value. It will not find every
              value, so we <a className="link" href="/tests">publish what it misses</a>. First
              release, in the Python SDK, on request.{" "}
              <a className="link" href={`${DOCS_URL}/docs/trust-vault`}>How Trust Vault works</a>
            </p>
            <p style={{ marginTop: 24 }}><a className="btn" href="/try">Try it in your browser</a></p>
          </div>
        </section>

        <section className="band" id="tests">
          <div className="wrap">
            <h2>We gave real AI models the chance to do harm</h2>
            <p className="soft lead" style={{ margin: "14px 0 34px" }}>
              Three open models ran as office agents with invented customer data, e-mail and a
              database. We counted what happened with and without Trust Hub.
            </p>
            <AgentTests rows={agentTests} />
            <p style={{ marginTop: 24, maxWidth: "74ch" }}>
              Our own test on a small scale, not an independent audit. In these runs the agent could
              act only through tools that asked Trust Hub first.{" "}
              <a className="link" href="/tests">See the method, all results and what we missed</a>
            </p>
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
          </div>
        </section>

        <section className="band" id="products">
          <div className="wrap">
            <h2>Thirteen products on one platform</h2>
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
                The SDK, gateway and console are open source under Apache 2.0. Read them, run our tests and improve them.
              </p>
              <a className="link" href={REPO_URL}>Get the code on GitHub</a>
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
                They run in OpenSSL. The build we host is not a FIPS 140-3 validated module, and Trust
                Hub has not had an outside security audit. Runtime checks protect only the systems
                where your software asks Trust Hub before it acts.
              </p>
              <p style={{ marginTop: 16 }}>
                <a className="link" href={`${DOCS_URL}/docs/security-model`}>Read the security model</a>
              </p>
            </div>
          </div>
        </section>

        <section className="band" id="challenge">
          <div className="wrap split">
            <h2>Try to break it</h2>
            <div>
              <p className="lead">
                We invite AI labs, security companies and researchers to attack Trust Hub on their own
                machines and publish what they find.
              </p>
              <p style={{ margin: "16px 0 24px", maxWidth: "64ch" }}>
                The test kit has six claims that one counter-example would disprove, the attack
                scenarios behind our results, and 240 labelled documents. Please do not test against
                this website or our customers.
              </p>
              <a className="btn" href={`${REPO_URL}/blob/main/CHALLENGE.md`}>Get the test kit</a>
            </div>
          </div>
        </section>

        <section className="band" id="pricing" style={{ paddingTop: 0 }}>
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
      <a className="btn plain" href={contactUrl("plan")}>Talk to us</a>
    </div>
  );
}

function Columns({ items }: { items: { title: string; text: string; guide?: string }[] }) {
  return (
    <div className="three">
      {items.map((i) => (
        <div key={i.title}>
          <h3>{i.title}</h3>
          <p className="soft" style={{ marginTop: 8 }}>{i.text}</p>
          {i.guide && <p style={{ marginTop: 8 }}><a className="link" href={`/guides/${i.guide}`}>What the rules ask for</a></p>}
        </div>
      ))}
    </div>
  );
}

function Message({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="status">
      <h3>{title}</h3>
      <p style={{ marginTop: 10 }}>{children}</p>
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
