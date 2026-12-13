import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { JsonLd } from "@/components/json-ld";
import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";
import { getGuide, guides } from "@/lib/guides";
import { SITE_NAME, SITE_URL } from "@/lib/site";

type Props = { params: Promise<{ slug: string }> };

export const dynamicParams = false;
export const generateStaticParams = () => guides.map(({ slug }) => ({ slug }));

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const guide = getGuide((await params).slug);
  if (!guide) return {};
  return {
    title: guide.title,
    description: guide.description,
    alternates: { canonical: `/guides/${guide.slug}` },
    openGraph: { type: "article", title: guide.title, description: guide.description, modifiedTime: guide.updated },
  };
}

export default async function GuidePage({ params }: Props) {
  const guide = getGuide((await params).slug);
  if (!guide) notFound();
  const updated = new Date(`${guide.updated}T12:00:00Z`).toLocaleDateString("en-US", { dateStyle: "long", timeZone: "UTC" });

  return (
    <>
      <JsonLd
        data={{
          "@context": "https://schema.org", "@type": "Article", headline: guide.title, description: guide.description,
          datePublished: guide.updated, dateModified: guide.updated, mainEntityOfPage: `${SITE_URL}/guides/${guide.slug}`,
          author: { "@type": "Organization", name: SITE_NAME, url: SITE_URL },
          publisher: { "@type": "Organization", name: SITE_NAME, url: SITE_URL },
        }}
      />
      <Navbar />
      <main className="band wrap">
        <article className="article">
          <h1>{guide.title}</h1>
          <p className="soft" style={{ margin: "14px 0 28px" }}>Updated {updated}</p>
          <p className="lead" style={{ fontWeight: 600 }}>{guide.answer}</p>
          {guide.sections.map((s) => (
            <section key={s.heading}>
              <h2>{s.heading}</h2>
              {s.list && <ul>{s.list.map((i) => <li key={i}>{i}</li>)}</ul>}
              {s.paragraphs?.map((p) => <p key={p}>{p}</p>)}
            </section>
          ))}
          <h2>Sources</h2>
          <ul>{guide.sources.map((s) => <li key={s.url}><a className="link" href={s.url}>{s.label}</a></li>)}</ul>
          <p style={{ marginTop: 40 }}><a className="btn" href="/">See how Trust Hub works</a></p>
        </article>
      </main>
      <Footer />
    </>
  );
}
