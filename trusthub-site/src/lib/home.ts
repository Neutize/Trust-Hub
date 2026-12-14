/** Landing page copy. Every claim here must be true of the code that is live. */

export const steps = [
  {
    title: "Identify the agent",
    text: "Each agent gets its own ID and signing key. Other systems can check the signature instead of trusting a shared API key.",
  },
  {
    title: "Hide private details",
    text: "Trust Vault swaps the names, numbers and keys it finds for random codes before the prompt leaves your systems. People who are allowed to see them get the real values back.",
  },
  {
    title: "Check the action",
    text: "Your policy says which agent may do what, and to which resource. A rule can also ask a person first, for that one request. If the check cannot run, the action is refused.",
  },
  {
    title: "Stop a suspect agent",
    text: "Trust Hub learns each agent's normal behavior and raises an alert when it changes. An agent reported for leaking data is quarantined, and its checks are refused until a person releases it.",
  },
  {
    title: "Keep the record",
    text: "Every answer to an agent and every approval goes into a signed record. Export it and check it yourself, offline.",
  },
];

export const news = [
  {
    title: "Ask a person first",
    text: "A rule can send a payment or a deletion to one or two people. Their yes counts once, for exactly that request. You see what is waiting in the console.",
  },
  {
    title: "Slow, quiet misuse",
    text: "Threat detection learns each agent's usual work and warns you when it drifts away a little at a time. New, and tested with simulated agents.",
  },
  {
    title: "A record you can check",
    text: "Every decision is signed with a post-quantum key. Keep a receipt outside Trust Hub, and nobody can change the past without you noticing.",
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
      { name: "Trust Vault", text: "Swaps sensitive values for random codes before a prompt reaches a model.", doc: "trust-vault" },
      { name: "AARTS", text: "Runtime checks on agent actions. A check that cannot run means no.", doc: "aarts" },
      { name: "Gateway", text: "Puts identity, policy, rate limits and audit in front of your services.", doc: "gateway-deployment" },
    ],
  },
  {
    title: "Detection",
    products: [
      { name: "ADR", text: "Learns normal behavior, raises alerts and quarantines agents.", doc: "adr" },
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

export const audiences: { title: string; text: string; guide?: string }[] = [
  {
    title: "Government agencies",
    text: "Give each agent its own ID and only the access its task needs. Run the gateway on your own servers if data must stay inside.",
    guide: "ai-agents-in-government",
  },
  {
    title: "Financial services",
    text: "Make production read-only, refuse payments from every agent except one, and hide the account numbers it finds from the model.",
    guide: "ai-agents-in-financial-services",
  },
  {
    title: "Healthcare",
    text: "Run the toolkit on your own servers to hide the patient details it finds, and limit what each agent may read or change.",
    guide: "ai-agents-in-healthcare",
  },
  {
    title: "Enterprise security and risk",
    text: "Put one set of rules across agents built by different teams, and see what each one was refused.",
  },
  {
    title: "Platform builders",
    text: "Add identity, rules and monitoring to the agents in your own product through the API, instead of building them yourself.",
  },
  {
    title: "Developers",
    text: "Use the Python SDK and command line, with adapters for LangChain, the Claude SDK, AutoGen and CrewAI.",
  },
];

export const faqs = [
  {
    q: "What is Universal Trust Hub?",
    a: "Universal Trust Hub is software for identifying, controlling and auditing AI agents. It gives each agent a verifiable ID, hides the sensitive details it finds from the model, checks actions against your policy, and keeps a tamper-evident record. It includes a web console, a gateway and a Python SDK.",
  },
  {
    q: "Can it stop a rogue AI agent?",
    a: "It can stop an agent from taking an action your policy forbids, as long as your software asks Trust Hub before each action. It cannot control an agent that reaches a system some other way, and it does not change what a model wants to do. Give agents the least access they need as well.",
  },
  {
    q: "Can an AI model work on sensitive data without seeing it?",
    a: "Often, yes. Trust Vault replaces the sensitive values it finds with codes such as [PERSON_7F3A9C]. The model writes its answer with the codes, and the real values are put back inside your systems. It does not find every value, so test it on your own documents first.",
  },
  {
    q: "Can it keep SSNs, card numbers and bank details away from an AI model?",
    a: "Yes, for the values it finds. In our test on 100 documents it had never seen, it hid 497 of 503 sensitive values. That included every Social Security number, card number, bank account number, passport or ID number and legal case number. Customer and vendor names were on a list we loaded first, which is also what we recommend to you. Without a list, a small AI model on the same computer found all 140 people and 55 of 59 companies. All documents were invented, and the test was our own.",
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
    a: "Yes. The gateway is open source and runs as a container on your own infrastructure. Our help with setting it up and running it is part of the Enterprise plan.",
  },
  {
    q: "Is it FIPS validated, FedRAMP authorized or SOC 2 audited?",
    a: "No, not today. Trust Hub uses ML-DSA and ML-KEM, the algorithms NIST standardized in FIPS 204 and FIPS 203, through OpenSSL. The build we host is not a FIPS 140-3 validated module. For your own servers there is an image that runs signatures, key exchange and hashes in a validated OpenSSL module, certificate 5586. Trust Hub itself is not validated and has not had an outside security audit.",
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
