import type { Metadata } from "next";
import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";
import { guides } from "@/lib/guides";

export const metadata: Metadata = {
  title: "Guides to AI agent identity and audit",
  description: "Short, plain-English guides to AI agent identity, audit trails and post-quantum signatures.",
  alternates: { canonical: "/guides" },
};

export default function Guides() {
  return (
    <>
      <Navbar />
      <main className="band wrap">
        <h1 style={{ marginBottom: 40 }}>Guides</h1>
        <div className="three">
          {guides.map((g) => (
            <div key={g.slug}>
              <h2 style={{ fontSize: "1.375rem" }}><a className="link" href={`/guides/${g.slug}`}>{g.title}</a></h2>
              <p className="soft" style={{ marginTop: 10 }}>{g.answer}</p>
            </div>
          ))}
        </div>
      </main>
      <Footer />
    </>
  );
}
