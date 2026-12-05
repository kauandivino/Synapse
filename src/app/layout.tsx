import type { Metadata, Viewport } from "next";
import { Barlow, Barlow_Condensed, IBM_Plex_Mono } from "next/font/google";
import { Toaster } from "sonner";
import { A11yProvider } from "@/lib/a11y";
import { DISGUISE_BOOT_SCRIPT } from "@/lib/disguiseBoot";
import { VaultProvider } from "@/components/vault/VaultProvider";
import { DisguiseGate } from "@/components/vault/Disguise";
import "./globals.css";

// Fontes auto-hospedadas pelo next/font: nenhum pedido ao Google parte do navegador (privacidade).
const body = Barlow({ subsets: ["latin"], weight: ["400", "500", "600", "700"], variable: "--font-body", display: "swap" });
const display = Barlow_Condensed({ subsets: ["latin"], weight: ["600", "700", "800"], variable: "--font-display", display: "swap" });
const mono = IBM_Plex_Mono({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-mono", display: "swap" });

export const metadata: Metadata = {
  title: "AEGIS",
  description: "Apoio e orientação. Protótipo de pesquisa com dados fictícios.",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
  formatDetection: { telephone: false },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#2b1645",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    // suppressHydrationWarning: o script de disfarce pode marcar <html> antes da hidratação (D22).
    <html lang="pt-BR" className={`${body.variable} ${display.variable} ${mono.variable}`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: DISGUISE_BOOT_SCRIPT }} />
      </head>
      <body>
        <A11yProvider>
          <VaultProvider>
            <DisguiseGate>{children}</DisguiseGate>
          </VaultProvider>
        </A11yProvider>
        <Toaster position="top-center" closeButton={false} duration={2600} toastOptions={{ className: "ui-toast" }} />
      </body>
    </html>
  );
}
