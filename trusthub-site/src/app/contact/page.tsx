import type { Metadata } from "next";
import { ContactForm } from "@/components/contact-form";
import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";
import { CONTACT_EMAIL } from "@/lib/contact";

const title = "Contact us";
const description = "Write to Universal Trust Hub about plans, the SDK, the test kit, support or a security weakness.";

export const metadata: Metadata = {
  title, description, alternates: { canonical: "/contact" }, openGraph: { title, description },
};

export default function Contact() {
  return (
    <>
      <Navbar />
      <main className="band wrap" style={{ maxWidth: 760 }}>
        <h1>{title}</h1>
        <p className="lead soft" style={{ margin: "18px 0 32px" }}>
          Our address is <strong>{CONTACT_EMAIL}</strong>. Write your message here, then choose where to send it from.
        </p>
        <ContactForm />
      </main>
      <Footer />
    </>
  );
}
