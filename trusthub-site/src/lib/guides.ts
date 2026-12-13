export interface Guide {
  slug: string;
  title: string;
  description: string;
  answer: string;
  updated: string;
  sections: { heading: string; paragraphs?: string[]; list?: string[] }[];
  sources: { label: string; url: string }[];
}

const UPDATED = "2026-12-13";

export const guides: Guide[] = [
  {
    slug: "ai-agent-identity",
    title: "What is AI agent identity?",
    description:
      "AI agent identity is a separate, verifiable ID for each agent. Learn why shared API keys fall short, what an agent ID should contain and how to start.",
    answer:
      "AI agent identity is a separate, verifiable ID given to one AI agent, so other systems can tell which agent is acting, who is responsible for it and what it is allowed to do.",
    updated: UPDATED,
    sections: [
      {
        heading: "Why a shared API key is not enough",
        paragraphs: [
          "An API key proves that the caller has the key. It does not say which agent is calling. If five agents share a key, the log shows one caller, and turning off one agent means changing the key for all five.",
          "Agents also act with less supervision than most software. They choose tools, read files and send messages based on what a model decides. That makes the question of who acted, and on whose behalf, harder to answer afterwards.",
        ],
      },
      {
        heading: "What an agent's identity should include",
        list: [
          "A unique ID that is never reused for another agent.",
          "A signing key that only that agent holds, so its messages can be checked.",
          "The organization or person responsible for it.",
          "What it is allowed to do, ideally as a signed credential with an end date.",
          "A way to revoke it that other systems can see.",
        ],
      },
      {
        heading: "How decentralized identifiers fit",
        paragraphs: [
          "A decentralized identifier, or DID, is an ID defined by a W3C standard. It points to a small document that lists public keys. Anyone who can read the document can check the agent's signature without calling a central login service.",
          "Trust Hub's agent IDs are modeled on that standard. They look like did:trusthub:organization:fingerprint, and the fingerprint comes from the agent's public key.",
        ],
      },
      {
        heading: "How to start",
        list: [
          "List the agents you run today and the keys each one uses.",
          "Give every agent its own ID and stop sharing keys between them.",
          "Write down what each agent may do, then enforce it at one checkpoint.",
          "Log the agent's ID with every action.",
          "Practice revoking one agent before you need to.",
        ],
      },
    ],
    sources: [
      { label: "W3C: Decentralized Identifiers (DIDs) v1.0", url: "https://www.w3.org/TR/did-core/" },
      { label: "W3C: Verifiable Credentials Data Model v2.0", url: "https://www.w3.org/TR/vc-data-model-2.0/" },
    ],
  },
  {
    slug: "audit-ai-agents",
    title: "How to audit what an AI agent did",
    description:
      "A useful AI agent audit trail records who acted, what was requested, which rule applied and the result. See what to log and how hash chains expose edits.",
    answer:
      "To audit an AI agent, record each action with the agent's ID, the request, the policy decision and the result, then store the records so that any later change can be detected.",
    updated: UPDATED,
    sections: [
      {
        heading: "What each record needs",
        list: [
          "The agent's own ID, not a shared account name.",
          "The person or system it was acting for.",
          "The action requested and the resource it touched.",
          "The decision, allowed or refused, and the rule that decided it.",
          "The time, and the result.",
        ],
        paragraphs: [
          "Record refusals as well as successes. A run of refused requests is often the first sign that an agent is confused, misconfigured or being manipulated.",
        ],
      },
      {
        heading: "Keep sensitive data out of the log",
        paragraphs: [
          "An audit log is copied, exported and kept for years. Store references and hashes where you can, not the contents of a customer file or a full prompt. The log should prove what happened without becoming a second copy of the data.",
        ],
      },
      {
        heading: "Make changes detectable",
        paragraphs: [
          "In a hash chain, every record contains the hash of the one before it. Changing an old record breaks every link after it, and a verification run shows where.",
          "A hash chain makes tampering evident. It does not prevent it, and it cannot tell you that a record was true when it was written. Keep a copy of the latest hash somewhere the log's administrator cannot change.",
        ],
      },
      {
        heading: "How Trust Hub does it",
        paragraphs: [
          "Trust Hub's ledger links entries with SHA3-256 and signs them. A Merkle proof lets you show that one entry belongs to the ledger without handing over the rest.",
        ],
      },
    ],
    sources: [
      { label: "NIST: AI Risk Management Framework", url: "https://www.nist.gov/itl/ai-risk-management-framework" },
      { label: "NIST FIPS 202: SHA-3 Standard", url: "https://csrc.nist.gov/pubs/fips/202/final" },
    ],
  },
  {
    slug: "post-quantum-signatures",
    title: "Post-quantum signatures for AI agents",
    description:
      "ML-DSA is NIST's main post-quantum signature standard, FIPS 204. Learn what it protects, how it differs from RSA and ECC, and what FIPS validation means.",
    answer:
      "A post-quantum signature is a digital signature designed to stay secure even against a large quantum computer. NIST standardized one, ML-DSA, in FIPS 204 in August 2024.",
    updated: UPDATED,
    sections: [
      {
        heading: "Why it matters for agents",
        paragraphs: [
          "Digital signatures show that a message came from a particular agent and was not changed. Most signatures today use RSA or elliptic curves, which a large enough quantum computer could break. Nobody knows when one will exist.",
          "Records that must be trusted for many years are the best reason to plan early. A signature made today may still need to hold up long after the system that made it is gone.",
        ],
      },
      {
        heading: "ML-DSA and ML-KEM do different jobs",
        list: [
          "ML-DSA, FIPS 204, signs messages. It answers: who sent this, and was it changed?",
          "ML-KEM, FIPS 203, sets up a shared secret. It is used to protect data in transit.",
        ],
      },
      {
        heading: "An approved algorithm is not a validated product",
        paragraphs: [
          "FIPS 203 and FIPS 204 describe algorithms. FIPS 140-3 is a separate program in which a laboratory tests a specific cryptographic module. Software can use ML-DSA and still not be validated, so ask a vendor for the module's certificate number.",
          "Trust Hub uses ML-DSA and ML-KEM through OpenSSL. The build we use is not a FIPS 140-3 validated module.",
        ],
      },
      {
        heading: "What to do now",
        list: [
          "List where you use RSA and elliptic-curve keys.",
          "Find the signatures and data that must stay trustworthy the longest.",
          "Choose software that lets you change algorithms later.",
          "Ask suppliers for their post-quantum plan and their validation status.",
        ],
      },
    ],
    sources: [
      { label: "NIST FIPS 204: Module-Lattice-Based Digital Signature Standard", url: "https://csrc.nist.gov/pubs/fips/204/final" },
      { label: "NIST FIPS 203: Module-Lattice-Based Key-Encapsulation Mechanism Standard", url: "https://csrc.nist.gov/pubs/fips/203/final" },
      { label: "NIST: Cryptographic Module Validation Program", url: "https://csrc.nist.gov/projects/cryptographic-module-validation-program" },
    ],
  },
  {
    slug: "stop-a-rogue-ai-agent",
    title: "How to stop a rogue AI agent",
    description:
      "Most agents that cause harm are not under attack. See how agents go wrong, which controls help, and what to do first when one misbehaves.",
    answer:
      "To stop a rogue AI agent, put a check between the agent and every system it can change, give it only the access its task needs, and keep a way to shut it off that does not depend on the agent.",
    updated: UPDATED,
    sections: [
      {
        heading: "Most harm has no attacker",
        paragraphs: [
          "A study of AI agent incidents published in November 2026 looked at 72 that caused real harm. In 62 of them nobody was attacking. The agent did what its task asked, but missed an ordinary hazard, such as a database shared with the live site.",
          "The hosting company Railway described one case from April 2026, in which an agent found a long-lived access token on disk and used it to delete a customer's database storage. The token allowed more than the job needed.",
        ],
      },
      {
        heading: "Put the limit outside the model",
        paragraphs: [
          "An instruction such as \"never delete production data\" is a request. A model can misread it, or be talked out of it by text in an e-mail or a web page. A check that runs outside the model gives the same answer however the model was persuaded.",
        ],
        list: [
          "Give each agent its own ID and only the access its task needs.",
          "Check every tool call against a policy before it runs. If the check fails to answer, refuse.",
          "Ask a person to approve anything that cannot be undone, such as a deletion, a payment or a message to someone outside.",
          "Keep backups where the agent's credentials cannot reach them.",
        ],
      },
      {
        heading: "When an agent misbehaves",
        list: [
          "Refuse its actions first, then investigate. A quarantine should not need the agent to cooperate.",
          "Revoke its credentials in the systems it could reach directly.",
          "Read the record: what it asked for, what was allowed and what was refused.",
          "Change the policy or the access before you release it.",
        ],
      },
      {
        heading: "What Trust Hub does, and what it cannot",
        paragraphs: [
          "Trust Hub checks each action against your policy, watches for unusual behavior, and refuses the checks of a quarantined agent. It works only where your software asks it before acting. An agent holding a database password it can use directly is outside its reach.",
        ],
      },
    ],
    sources: [
      { label: "ROGUE-AI: a study of AI agent incidents, arXiv 2611.26553", url: "https://arxiv.org/html/2611.26553v1" },
      { label: "Railway: Your AI wants to nuke your database", url: "https://blog.railway.com/p/your-ai-wants-to-nuke-your-database" },
      { label: "OWASP Top 10 for Agentic Applications", url: "https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/" },
    ],
  },
  {
    slug: "keep-sensitive-data-out-of-ai-prompts",
    title: "How to keep sensitive data out of AI prompts",
    description:
      "Replace names, numbers and keys with random codes before a prompt leaves your systems, then put them back. Learn how it works and where it fails.",
    answer:
      "Replace each sensitive value with a random code before the prompt leaves your systems, let the model work with the codes, and put the real values back in the answer afterwards. This is called tokenization.",
    updated: UPDATED,
    sections: [
      {
        heading: "How it works",
        list: [
          "Find the sensitive values in the prompt, and in every document or tool result the model will read.",
          "Swap each one for a code that says what it is, such as [PERSON_7F3A9C]. The same person gets the same code, so the text still makes sense.",
          "Send the version with codes to the model.",
          "Put the real values back inside your own systems, for people allowed to see them.",
        ],
      },
      {
        heading: "Finding the values is the hard part",
        paragraphs: [
          "Card numbers and e-mail addresses have a shape that software can recognize. Names in a sentence do not. Combine several methods: patterns, the customer and employee names you already hold, the fields you know are sensitive, and a language model running on your own computers.",
          "Measure the result on your own documents, and count what was missed as well as what was found.",
        ],
      },
      {
        heading: "Random codes, not look-alikes",
        paragraphs: [
          "Some tools swap a card number for another that looks real. That can be mistaken for true data, and it gives away the shape of the original. A plain random code cannot be confused with the real thing.",
        ],
      },
      {
        heading: "What it does not protect",
        list: [
          "Values that were not found.",
          "What the rest of the text gives away, such as a job title only one person holds.",
          "Actions. An agent that cannot read a name can still delete the record it belongs to.",
        ],
      },
    ],
    sources: [
      { label: "NIST SP 800-188: De-Identifying Government Datasets", url: "https://csrc.nist.gov/pubs/sp/800/188/final" },
      { label: "OWASP Top 10 for LLM Applications: Sensitive Information Disclosure", url: "https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/" },
    ],
  },
];

export const getGuide = (slug: string) => guides.find((g) => g.slug === slug);
