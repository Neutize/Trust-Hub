const DOCS = "https://docs.universaltrusthub.com";
const CONSOLE = "https://console.universaltrusthub.com";
const GITHUB = "https://github.com/smaan712gb/Trust-Hub";
const PYPI = "https://pypi.org/project/trusthub-sdk/";

export function Footer() {
  return (
    <footer className="border-t border-border bg-muted/50">
      <div className="max-w-7xl mx-auto px-6 py-12">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
          <div>
            <h3 className="font-semibold mb-3">Products</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><a href={`${DOCS}/docs/dids`} className="hover:text-foreground">Identity (DIDs)</a></li>
              <li><a href={`${DOCS}/docs/gateway-deployment`} className="hover:text-foreground">Gateway</a></li>
              <li><a href={`${DOCS}/docs/trust-ledger`} className="hover:text-foreground">Trust Ledger</a></li>
              <li><a href={`${DOCS}/docs/verifiable-credentials`} className="hover:text-foreground">Credentials</a></li>
              <li><a href={`${DOCS}/docs/adr`} className="hover:text-foreground">ADR (Threat Detection)</a></li>
              <li><a href={`${DOCS}/docs/aarts`} className="hover:text-foreground">AARTS (Runtime Safety)</a></li>
              <li><a href={`${DOCS}/docs/skill-ids`} className="hover:text-foreground">Skill ID</a></li>
              <li><a href={`${DOCS}/docs/beacon`} className="hover:text-foreground">Beacon (Threat Intel)</a></li>
              <li><a href={`${DOCS}/docs/rwa-governance`} className="hover:text-foreground">RWA Governance</a></li>
              <li><a href={`${DOCS}/docs/federation`} className="hover:text-foreground">Federation</a></li>
            </ul>
          </div>
          <div>
            <h3 className="font-semibold mb-3">Developers</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><a href={`${DOCS}/docs/installation`} className="hover:text-foreground">Getting Started</a></li>
              <li><a href={`${DOCS}/docs/quickstart`} className="hover:text-foreground">Quickstart</a></li>
              <li><a href={`${DOCS}/docs/trust-agent`} className="hover:text-foreground">API Reference</a></li>
              <li><a href={`${DOCS}/docs/console-overview`} className="hover:text-foreground">Console API</a></li>
              <li><a href={`${DOCS}/docs/cli-overview`} className="hover:text-foreground">CLI Reference</a></li>
              <li><a href={`${DOCS}/docs/langchain-integration`} className="hover:text-foreground">LangChain Integration</a></li>
              <li><a href={`${DOCS}/docs/claude-integration`} className="hover:text-foreground">Claude SDK Integration</a></li>
              <li><a href={`${DOCS}/docs/changelog`} className="hover:text-foreground">Changelog</a></li>
            </ul>
          </div>
          <div>
            <h3 className="font-semibold mb-3">Resources</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><a href={DOCS} className="hover:text-foreground">Documentation</a></li>
              <li><a href={CONSOLE} className="hover:text-foreground">Console Dashboard</a></li>
              <li><a href={GITHUB} className="hover:text-foreground">GitHub</a></li>
              <li><a href={PYPI} className="hover:text-foreground">PyPI Package</a></li>
              <li><a href="#pricing" className="hover:text-foreground">Pricing</a></li>
              <li><a href="#security" className="hover:text-foreground">Security Levels</a></li>
            </ul>
          </div>
          <div>
            <h3 className="font-semibold mb-3">Open Source</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><a href={`${GITHUB}/blob/main/LICENSE`} className="hover:text-foreground">Apache 2.0 License</a></li>
              <li><a href={`${GITHUB}/issues`} className="hover:text-foreground">Report an Issue</a></li>
              <li><a href={`${GITHUB}/pulls`} className="hover:text-foreground">Contribute</a></li>
              <li><a href={`${DOCS}/docs/architecture-overview`} className="hover:text-foreground">Architecture</a></li>
              <li><a href={`${DOCS}/docs/security-model`} className="hover:text-foreground">Security Model</a></li>
            </ul>
          </div>
        </div>
        <div className="mt-12 pt-8 border-t border-border flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-muted-foreground">
          <p>&copy; {new Date().getFullYear()} Trust Hub. All rights reserved.</p>
          <p>Post-quantum trust infrastructure for AI agents and humans</p>
        </div>
      </div>
    </footer>
  );
}
