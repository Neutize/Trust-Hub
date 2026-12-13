export interface DocPage {
  slug: string;
  title: string;
  section: string;
}

export interface DocSection {
  title: string;
  pages: DocPage[];
}

export const docSections: DocSection[] = [
  {
    title: "Getting Started",
    pages: [
      { slug: "installation", title: "Installation", section: "getting-started" },
      { slug: "quickstart", title: "Quickstart", section: "getting-started" },
      { slug: "configuration", title: "Configuration", section: "getting-started" },
    ],
  },
  {
    title: "Core Concepts",
    pages: [
      { slug: "dids", title: "Decentralized Identifiers", section: "concepts" },
      { slug: "pqc-cryptography", title: "Post-Quantum Cryptography", section: "concepts" },
      { slug: "trust-ledger", title: "Trust Ledger", section: "concepts" },
      { slug: "merkle-proofs", title: "Merkle Proofs", section: "concepts" },
      { slug: "verifiable-credentials", title: "Verifiable Credentials", section: "concepts" },
      { slug: "trust-scoring", title: "Trust Scoring", section: "concepts" },
      { slug: "federation", title: "Federation", section: "concepts" },
      { slug: "policy-engine", title: "Policy Engine", section: "concepts" },
      { slug: "audit-chain", title: "Audit Chain", section: "concepts" },
      { slug: "adr", title: "Agent Detection & Response", section: "concepts" },
      { slug: "skill-ids", title: "Skill IDs", section: "concepts" },
      { slug: "trust-vault", title: "Trust Vault", section: "concepts" },
      { slug: "aarts", title: "AARTS Protocol", section: "concepts" },
      { slug: "beacon", title: "Threat Intelligence (Beacon)", section: "concepts" },
      { slug: "rwa-governance", title: "RWA Tokenization Governance", section: "concepts" },
    ],
  },
  {
    title: "API Reference",
    pages: [
      { slug: "trust-agent", title: "TrustAgent", section: "api" },
      { slug: "did-resolver", title: "DIDResolver", section: "api" },
      { slug: "pqc-signer", title: "PQCSigner", section: "api" },
      { slug: "ledger-store", title: "LedgerStore", section: "api" },
      { slug: "trust-scorer", title: "TrustScorer", section: "api" },
      { slug: "credential-issuer", title: "CredentialIssuer", section: "api" },
      { slug: "credential-verifier", title: "CredentialVerifier", section: "api" },
      { slug: "policy-engine-api", title: "PolicyEngine", section: "api" },
      { slug: "audit-logger", title: "AuditLogger", section: "api" },
      { slug: "behavior-monitor-api", title: "BehaviorMonitor", section: "api" },
      { slug: "skill-registry-api", title: "SkillRegistry", section: "api" },
      { slug: "security-engine-api", title: "SecurityEngine", section: "api" },
      { slug: "beacon-api", title: "BeaconPublisher / Receiver", section: "api" },
      { slug: "tokenization-governor-api", title: "TokenizationGovernor", section: "api" },
    ],
  },
  {
    title: "Console API",
    pages: [
      { slug: "console-overview", title: "Overview", section: "console-api" },
      { slug: "identity-endpoints", title: "Identity Endpoints", section: "console-api" },
      { slug: "policy-endpoints", title: "Policy Endpoints", section: "console-api" },
      { slug: "audit-endpoints", title: "Audit Endpoints", section: "console-api" },
      { slug: "ledger-endpoints", title: "Ledger Endpoints", section: "console-api" },
      { slug: "organization-endpoints", title: "Organization Endpoints", section: "console-api" },
      { slug: "adr-endpoints", title: "ADR Endpoints", section: "console-api" },
      { slug: "skillid-endpoints", title: "Skill ID Endpoints", section: "console-api" },
      { slug: "aarts-endpoints", title: "AARTS Endpoints", section: "console-api" },
      { slug: "beacon-endpoints", title: "Beacon Endpoints", section: "console-api" },
      { slug: "rwa-endpoints", title: "RWA Endpoints", section: "console-api" },
      { slug: "billing-endpoints", title: "Billing Endpoints", section: "console-api" },
    ],
  },
  {
    title: "Guides",
    pages: [
      { slug: "credential-exchange", title: "Credential Exchange", section: "guides" },
      { slug: "federation-setup", title: "Federation Setup", section: "guides" },
      { slug: "policy-management", title: "Policy Management", section: "guides" },
      { slug: "trust-scoring-guide", title: "Trust Scoring Guide", section: "guides" },
      { slug: "gateway-deployment", title: "Gateway Deployment", section: "guides" },
      { slug: "langchain-integration", title: "LangChain Integration", section: "guides" },
      { slug: "claude-integration", title: "Claude SDK Integration", section: "guides" },
    ],
  },
  {
    title: "CLI Reference",
    pages: [
      { slug: "cli-overview", title: "Overview", section: "cli" },
      { slug: "cli-identity", title: "trusthub did", section: "cli" },
      { slug: "cli-sign", title: "trusthub sign", section: "cli" },
      { slug: "cli-audit", title: "trusthub audit", section: "cli" },
      { slug: "cli-ledger", title: "trusthub ledger", section: "cli" },
      { slug: "cli-credentials", title: "trusthub credential", section: "cli" },
      { slug: "cli-federation", title: "trusthub federation", section: "cli" },
      { slug: "cli-console", title: "trusthub console", section: "cli" },
    ],
  },
  {
    title: "Architecture",
    pages: [
      { slug: "architecture-overview", title: "Overview", section: "architecture" },
      { slug: "security-model", title: "Security Model", section: "architecture" },
      { slug: "data-model", title: "Data Model", section: "architecture" },
    ],
  },
  {
    title: "Changelog",
    pages: [
      { slug: "changelog", title: "Changelog", section: "changelog" },
    ],
  },
];

export function getAllPages(): DocPage[] {
  return docSections.flatMap((s) => s.pages);
}

export function getPage(slug: string): DocPage | undefined {
  return getAllPages().find((p) => p.slug === slug);
}
