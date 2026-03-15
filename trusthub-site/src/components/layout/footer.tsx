export function Footer() {
  return (
    <footer className="border-t border-border bg-muted/50">
      <div className="max-w-7xl mx-auto px-6 py-12">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
          <div>
            <h3 className="font-semibold mb-3">Core Products</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><a href="#products" className="hover:text-foreground">Identity</a></li>
              <li><a href="#products" className="hover:text-foreground">Gateway</a></li>
              <li><a href="#products" className="hover:text-foreground">Ledger</a></li>
              <li><a href="#products" className="hover:text-foreground">Credentials</a></li>
              <li><a href="#products" className="hover:text-foreground">Console</a></li>
              <li><a href="#products" className="hover:text-foreground">Federation</a></li>
            </ul>
          </div>
          <div>
            <h3 className="font-semibold mb-3">Security & Compliance</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><a href="#products" className="hover:text-foreground">ADR (Threat Detection)</a></li>
              <li><a href="#products" className="hover:text-foreground">AARTS (Runtime Safety)</a></li>
              <li><a href="#products" className="hover:text-foreground">Skill ID</a></li>
              <li><a href="#products" className="hover:text-foreground">Beacon (Threat Intel)</a></li>
              <li><a href="#products" className="hover:text-foreground">RWA Governance</a></li>
              <li><a href="#products" className="hover:text-foreground">Policy Engine</a></li>
            </ul>
          </div>
          <div>
            <h3 className="font-semibold mb-3">Developers</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><a href="https://docs.universaltrusthub.com" className="hover:text-foreground">Documentation</a></li>
              <li><a href="https://docs.universaltrusthub.com/docs/console-overview" className="hover:text-foreground">API Reference</a></li>
              <li><a href="https://docs.universaltrusthub.com/docs/quickstart" className="hover:text-foreground">Quickstart</a></li>
              <li><a href="https://docs.universaltrusthub.com/docs/cli-overview" className="hover:text-foreground">CLI</a></li>
              <li><a href="https://github.com/smaan712gb/Trust-Hub" className="hover:text-foreground">GitHub</a></li>
            </ul>
          </div>
          <div>
            <h3 className="font-semibold mb-3">Platform</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><a href="#pricing" className="hover:text-foreground">Pricing</a></li>
              <li><a href="#security" className="hover:text-foreground">Security</a></li>
              <li><a href="https://console.universaltrusthub.com" className="hover:text-foreground">Console</a></li>
              <li><a href="https://github.com/smaan712gb/Trust-Hub/blob/main/LICENSE" className="hover:text-foreground">License (Apache 2.0)</a></li>
            </ul>
          </div>
        </div>
        <div className="mt-12 pt-8 border-t border-border flex items-center justify-between text-sm text-muted-foreground">
          <p>&copy; {new Date().getFullYear()} Trust Hub. All rights reserved.</p>
          <p>Post-quantum trust infrastructure for AI agents</p>
        </div>
      </div>
    </footer>
  );
}
