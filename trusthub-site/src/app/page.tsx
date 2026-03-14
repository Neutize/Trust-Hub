import { Navbar } from "@/components/layout/navbar";
import { Footer } from "@/components/layout/footer";
import { Hero } from "@/components/sections/hero";
import { Problem } from "@/components/sections/problem";
import { Products } from "@/components/sections/products";
import { Features } from "@/components/sections/features";
import { Architecture } from "@/components/sections/architecture";
import { Security } from "@/components/sections/security";
import { CodeExamples } from "@/components/sections/code-examples";
import { Pricing } from "@/components/sections/pricing";
import { CTA } from "@/components/sections/cta";

export default function Home() {
  return (
    <>
      <Navbar />
      <Hero />
      <Problem />
      <Products />
      <Features />
      <Architecture />
      <Security />
      <CodeExamples />
      <Pricing />
      <CTA />
      <Footer />
    </>
  );
}
