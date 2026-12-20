import "./globals.css";
import Link from "next/link";
import type { ReactNode } from "react";

export const metadata = {
  title: "Lawyer Navigator AI — find and check attorneys in Washington",
  description: "AI-assisted, source-linked attorney search. Not a law firm; no legal advice.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <nav className="nav">
          <Link href="/" className="logo">Lawyer Navigator AI</Link>
          <div className="nav-links">
            <Link href="/compare">Compare</Link>
            <Link href="/methodology">How we score</Link>
          </div>
        </nav>
        <main className="wrap">{children}</main>
        <footer className="foot">
          Lawyer Navigator AI is an independent information service. It is not a law firm or a lawyer referral
          service, does not give legal advice, and does not recommend any attorney. Paid placements are labelled
          and never change rankings. Currently covering Washington State. Demo data is fictional.
        </footer>
      </body>
    </html>
  );
}
