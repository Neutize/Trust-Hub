/** Landing page copy. Every claim here must be true of the code that is live. */

export const steps = [
  {
    title: "Identify the agent",
    text: "Each agent gets its own ID and signing key. Other systems can check the signature instead of trusting a shared API key.",
  },
  {
    title: "Check the action",
    text: "Your policy says which agent may do what, and to which resource. If the check cannot run, the action is refused.",
  },
  {
    title: "Stop a suspect agent",
    text: "Quarantine an agent in the console and its runtime checks are refused. With the Python SDK you can also score unusual behavior.",
  },
  {
    title: "Keep the record",
    text: "Entries are linked by hash, so an edit to past history shows up when the chain is verified.",
  },
];

export const news = [
  {
    title: "Your own account",
    text: "Create an organization in the console and sign in with its key. Each organization's data is stored separately.",
  },
  {
    title: "A 14-day Pro trial",
    text: "Start Pro from the billing page, then change your card or cancel there yourself.",
  },
  {
    title: "Accounts that last",
    text: "Organizations, keys and plans are now kept on lasting storage, and each plan's limits are applied automatically.",
  },
];

export const groups: { title: string; products: { name: string; text: string; doc: string }[] }[] = [
  {
    title: "Identity and credentials",
    products: [
      { name: "Identity", text: "Decentralized IDs for agents and people, modeled on W3C DID Core.", doc: "dids" },
      { name: "Credentials", text: "Issue, present and verify signed statements about what an agent may do.", doc: "verifiable-credentials" },
      { name: "Federation", text: "Look up and weigh agents that belong to another organization.", doc: "federation" },
    ],
  },
  {
    title: "Control",
    products: [
      { name: "Policy Engine", text: "Role-based rules with pattern matching and dry-run testing.", doc: "policy-engine" },
      { name: "AARTS", text: "Runtime checks on agent actions. A check that cannot run means no.", doc: "aarts" },
      { name: "Gateway", text: "Puts identity, policy, rate limits and audit in front of your services.", doc: "gateway-deployment" },
    ],
  },
  {
    title: "Detection",
    products: [
      { name: "ADR", text: "Agent quarantine in the console, and behavior scoring in the Python SDK.", doc: "adr" },
      { name: "Skill ID", text: "Fingerprints that help detect look-alike or altered tools.", doc: "skill-ids" },
      { name: "Beacon", text: "Signed threat alerts that other organizations can check.", doc: "beacon" },
    ],
  },
  {
    title: "Evidence",
    products: [
      { name: "Ledger", text: "Hash-chained records with Merkle proofs for a single entry.", doc: "trust-ledger" },
      { name: "RWA Governance", text: "Rule checks and an audit trail for tokenized real-world assets.", doc: "rwa-governance" },
      { name: "Console", text: "One place to manage identity, policy, audit and billing.", doc: "console-overview" },
    ],
  },
];

export const audiences = [
  {
    title: "Government teams",
    text: "Show who authorized an agent, what it was allowed to do and what it did. Run the gateway on your own servers if data must stay inside.",
  },
  {
    title: "Enterprise security and risk",
    text: "Put one policy and one record across agents built by different teams, then export the audit trail for review.",
  },
  {
    title: "Developers",
    text: "Use the Python SDK and command line, with adapters for LangChain, the Claude SDK, AutoGen and CrewAI.",
  },
];

export const faqs = [
  {
    q: "What is Universal Trust Hub?",
    a: "Universal Trust Hub is software for identifying, controlling and auditing AI agents. It gives each agent a verifiable ID, checks actions against your policy, and keeps a tamper-evident record. It includes a web console, a gateway and a Python SDK.",
  },
  {
    q: "Why does an AI agent need its own identity?",
    a: "When several agents share one API key, the logs cannot show which agent acted. A separate ID and signing key for each agent lets you set its permissions, trace its actions and shut it off without stopping the others.",
  },
  {
    q: "What does tamper-evident mean?",
    a: "Each record includes the hash of the one before it. If someone changes an old record, the hashes no longer match and verification fails. It does not stop a change from being made; it makes the change detectable.",
  },
  {
    q: "Can we run it on our own servers?",
    a: "Yes. The gateway runs as a container on your own infrastructure. Self-hosting is part of the Enterprise plan and is arranged with us by email.",
  },
  {
    q: "Is it FIPS validated, FedRAMP authorized or SOC 2 audited?",
    a: "No, not today. Trust Hub uses ML-DSA and ML-KEM, the algorithms NIST standardized in FIPS 204 and FIPS 203, but the current open-source implementations are described by their authors as educational and are not FIPS 140-3 validated. Do not rely on them yet to protect sensitive production data.",
  },
  {
    q: "How much does it cost?",
    a: "Community is free. Pro is $99 a month after a 14-day free trial. Enterprise is priced by quote and can be bought by contacting us.",
  },
  {
    q: "Which agent frameworks does it work with?",
    a: "The Python SDK has adapters for LangChain, the Claude SDK, AutoGen and CrewAI. Other systems can call the gateway over HTTP.",
  },
];
