import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Shell } from "@/components/dashboard/Shell";
import { ServiceWorker } from "@/components/pwa/ServiceWorker";
import splash from "@/lib/pwa/splash.json";

export const metadata: Metadata = {
  title: "LANZO AI HQ",
  description: "The virtual headquarters of an AI-operated content company.",
  applicationName: "LANZO AI HQ",
  appleWebApp: {
    capable: true,
    title: "LANZO HQ",
    statusBarStyle: "black-translucent",
    startupImage: splash,
  },
  icons: {
    icon: [
      { url: "/icons/favicon-32.png", sizes: "32x32", type: "image/png" },
      { url: "/icons/icon.svg", type: "image/svg+xml" },
    ],
    apple: [{ url: "/icons/apple-touch-icon.png", sizes: "180x180" }],
  },
  formatDetection: { telephone: false },
};

export const viewport: Viewport = {
  themeColor: "#04070f",
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  colorScheme: "dark",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased">
        <ServiceWorker />
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
