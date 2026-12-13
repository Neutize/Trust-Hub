import Link from "next/link";

export function DocsHeader() {
  return (
    <header className="h-14 border-b border-border flex items-center justify-between px-6 bg-background sticky top-0 z-50">
      <div className="flex items-center gap-4">
        <Link href="/" className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-md bg-primary flex items-center justify-center">
            <span className="text-primary-foreground font-bold text-xs">TH</span>
          </div>
          <span className="font-bold">Trust Hub Docs</span>
        </Link>
      </div>
      <div className="flex items-center gap-4 text-sm">
        <a href="https://console.universaltrusthub.com" className="text-muted-foreground hover:text-foreground">Console</a>
        <a href="https://www.universaltrusthub.com" className="text-muted-foreground hover:text-foreground">Website</a>
        <a href="https://www.universaltrusthub.com/contact?about=problem" className="text-muted-foreground hover:text-foreground">Contact</a>
      </div>
    </header>
  );
}
