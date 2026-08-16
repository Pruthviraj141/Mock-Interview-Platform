import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Providers } from "@/components/providers";
import { cn } from "@/lib/utils";

const inter = Inter({ subsets: ["latin"], variable: "--font-sans" });

export const metadata: Metadata = {
  title: "AI Placement Arena",
  description: "AI Interview Infrastructure Platform for Indian Students",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body
        className={cn("min-h-screen bg-background font-sans antialiased", inter.variable)}
      >
        <Providers>
          {children}
        </Providers>
      </body>
    </html>
  );
}
