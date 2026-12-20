import "./globals.css";
import Link from "next/link";
import type { ReactNode } from "react";
import { Scales } from "@/components/Icons";

export const metadata = {
  title: "Lawyer Navigator AI — find and check attorneys in Washington",
  description: "AI-assisted, source-linked attorney search. Not a law firm; no legal advice.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Inter:wght@400;500;600&display=swap" />
        <meta name="theme-color" content="#0b0d12" />
      </head>
      <body>
        <nav className="nav">
          <Link href="/" className="logo"><Scales size={30} /><b>Lawyer Navigator</b><i>AI</i></Link>
          <div className="nav-links">
            <Link href="/compare">Compare</Link>
            <Link href="/methodology">Method</Link>
          </div>
        </nav>
        <main className="wrap">{children}</main>
        <footer className="foot">
          <div className="seal"><Scales size={26} /></div>
          Lawyer Navigator AI is an independent information service. It is not a law firm or a lawyer referral
          service, does not give legal advice, and does not recommend any attorney. Paid placements are labelled
          and never change rankings. Currently covering Washington State. Demo data is fictional.
        </footer>
      </body>
    </html>
  );
}
