import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { isValidElement, type ReactNode } from "react";
import { docSections, getAllPages, getPage } from "@/lib/docs";
import { content, P } from "@/lib/content";

export function generateStaticParams() {
  return getAllPages().map((p) => ({ slug: p.slug }));
}

type Props = { params: Promise<{ slug: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const page = getPage(slug);
  if (!page) return {};
  const section = docSections.find((s) => s.pages.some((p) => p.slug === slug));
  const title = page.title === "Overview" ? `${section?.title} overview` : page.title;
  return {
    title,
    description: firstParagraph(content[slug]) ?? `${title}: reference and examples for Universal Trust Hub.`,
    alternates: { canonical: `/docs/${slug}` },
  };
}

/** The page's opening paragraph as plain text, for search results. */
function firstParagraph(node: ReactNode): string | undefined {
  if (Array.isArray(node)) {
    for (const child of node) {
      const found = firstParagraph(child);
      if (found) return found;
    }
    return undefined;
  }
  if (!isValidElement<{ children?: ReactNode }>(node)) return undefined;
  if (node.type !== P) return firstParagraph(node.props.children);
  const text = plainText(node).replace(/\s+/g, " ").trim();
  return text.length <= 160 ? text : `${text.slice(0, 157).replace(/\s+\S*$/, "")}...`;
}

function plainText(node: ReactNode): string {
  if (Array.isArray(node)) return node.map(plainText).join("");
  if (isValidElement<{ children?: ReactNode }>(node)) return plainText(node.props.children);
  return typeof node === "string" || typeof node === "number" ? String(node) : "";
}

export default async function DocPage({ params }: Props) {
  const { slug } = await params;
  const page = getPage(slug);
  if (!page) notFound();

  const pageContent = content[slug];
  if (!pageContent) notFound();

  return <>{pageContent}</>;
}
