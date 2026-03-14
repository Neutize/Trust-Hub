import { notFound } from "next/navigation";
import { getAllPages, getPage } from "@/lib/docs";
import { content } from "@/lib/content";

export function generateStaticParams() {
  return getAllPages().map((p) => ({ slug: p.slug }));
}

export function generateMetadata({ params }: { params: Promise<{ slug: string }> }) {
  // Next.js 15 requires async params but generateMetadata is sync for static
  return { title: "Trust Hub Docs" };
}

export default async function DocPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const page = getPage(slug);
  if (!page) notFound();

  const pageContent = content[slug];
  if (!pageContent) notFound();

  return <>{pageContent}</>;
}
