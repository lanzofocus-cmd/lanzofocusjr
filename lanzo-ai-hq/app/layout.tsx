import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Shell } from "@/components/dashboard/Shell";

export const metadata: Metadata = {
  title: "LANZO AI HQ",
  description: "The virtual headquarters of an AI-operated content company.",
};

export const viewport: Viewport = { themeColor: "#04070f", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased">
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
