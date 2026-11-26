import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Dengue Watch Sri Lanka",
  description:
    "Trilingual (Sinhala, Tamil, English) dengue prevention, district case atlas, verified citizen reporting, and public health alerts platform for Sri Lanka.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
