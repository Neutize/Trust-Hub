export function Footer() {
  return (
    <footer className="border-t border-border bg-muted/50">
      <div className="max-w-7xl mx-auto px-6 py-12">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
          <div>
            <h3 className="font-semibold mb-3">Products</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><a href="#products" className="hover:text-foreground">Identity</a></li>
              <li><a href="#products" className="hover:text-foreground">Gateway</a></li>
              <li><a href="#products" className="hover:text-foreground">Ledger</a></li>
              <li><a href="#products" className="hover:text-foreground">Console</a></li>
              <li><a href="#products" className="hover:text-foreground">Credentials</a></li>
            </ul>
          </div>
          <div>
            <h3 className="font-semibold mb-3">Developers</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><a href="https://docs.universaltrusthub.com" className="hover:text-foreground">Documentation</a></li>
              <li><a href="#" className="hover:text-foreground">API Reference</a></li>
              <li><a href="#" className="hover:text-foreground">Examples</a></li>
              <li><a href="#" className="hover:text-foreground">CLI</a></li>
            </ul>
          </div>
          <div>
            <h3 className="font-semibold mb-3">Company</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><a href="#" className="hover:text-foreground">About</a></li>
              <li><a href="#" className="hover:text-foreground">Blog</a></li>
              <li><a href="#" className="hover:text-foreground">Careers</a></li>
            </ul>
          </div>
          <div>
            <h3 className="font-semibold mb-3">Legal</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><a href="#" className="hover:text-foreground">Privacy</a></li>
              <li><a href="#" className="hover:text-foreground">Terms</a></li>
              <li><a href="#" className="hover:text-foreground">License (Apache 2.0)</a></li>
            </ul>
          </div>
        </div>
        <div className="mt-12 pt-8 border-t border-border flex items-center justify-between text-sm text-muted-foreground">
          <p>&copy; {new Date().getFullYear()} Trust Hub. All rights reserved.</p>
          <p>Post-quantum trust infrastructure</p>
        </div>
      </div>
    </footer>
  );
}
