import { DocsHeader } from "@/components/docs-header";
import { Sidebar } from "@/components/sidebar";

export default function DocsLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-background">
      <DocsHeader />
      <div className="flex">
        <Sidebar />
        <main className="flex-1 min-w-0 p-8 lg:p-12">
          <article className="prose max-w-3xl">{children}</article>
        </main>
      </div>
    </div>
  );
}
