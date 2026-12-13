import { CONSOLE_URL, DOCS_URL } from "@/lib/site";

const links = [
  { label: "How it works", href: "/#how" },
  { label: "Products", href: "/#products" },
  { label: "Trust Bot", href: "/try" },
  { label: "Test results", href: "/tests" },
  { label: "Pricing", href: "/#pricing" },
  { label: "Guides", href: "/guides" },
  { label: "Docs", href: DOCS_URL },
];

export function Navbar() {
  return (
    <nav className="nav" aria-label="Main">
      <div className="wrap">
        <a href="/" className="brand">
          <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
            <rect width="32" height="32" rx="6" fill="#fff" />
            <g fill="none" stroke="#56122a" strokeWidth="1.6">
              {[0, 45, 90, 135].map((r) => (
                <ellipse key={r} cx="16" cy="16" rx="11" ry="5" transform={`rotate(${r} 16 16)`} />
              ))}
            </g>
          </svg>
          Universal Trust Hub
        </a>
        <div className="menu">
          {links.map((l) => (
            <a key={l.label} href={l.href}>{l.label}</a>
          ))}
          <a href={CONSOLE_URL} className="btn">Open console</a>
        </div>
        <details className="drawer">
          <summary>Menu</summary>
          <div>
            {links.map((l) => (
              <a key={l.label} href={l.href}>{l.label}</a>
            ))}
            <a href={CONSOLE_URL}>Open console</a>
          </div>
        </details>
      </div>
    </nav>
  );
}
