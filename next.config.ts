import type { NextConfig } from "next";

const isDev = process.env.NODE_ENV !== "production";
const apiOrigin = process.env.AEGIS_API_ORIGIN ?? "http://127.0.0.1:8000";

const contentSecurityPolicy = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  // blob: fotos do cofre decifradas na tela (D22). Nada externo.
  "img-src 'self' data: blob:",
  // MapLibre: o worker é servido do próprio site (public/maplibre); blob: fica como alternativa do motor.
  "worker-src 'self' blob:",
  "font-src 'self'",
  // Ruas do mapa (OpenFreeMap) só carregam se ela ligar "Mostrar ruas" (D22); o padrão não usa nada externo.
  `connect-src 'self' https://tiles.openfreemap.org${isDev ? " ws: wss:" : ""}`,
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "object-src 'none'",
].join("; ");

const securityHeaders = [
  { key: "Content-Security-Policy", value: contentSecurityPolicy },
  { key: "Referrer-Policy", value: "no-referrer" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  // Localização: só no próprio site e só se ela tocar em "Perto de mim" no mapa; a posição não sai do aparelho.
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(self)" },
  { key: "X-Robots-Tag", value: "noindex, nofollow" },
];

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // O indicador do modo de desenvolvimento cobria o botão 190 da barra de ajuda (erros continuam aparecendo).
  devIndicators: false,
  async headers() {
    return [
      { source: "/:path*", headers: securityHeaders },
      // Service worker opcional (D22): sempre a versão mais nova.
      { source: "/sw.js", headers: [{ key: "Cache-Control", value: "no-cache, no-store, must-revalidate" }] },
      // Páginas não ficam em cache (o conteúdo da sessão vive só na memória do navegador).
      { source: "/((?!_next/static|_next/image).*)", headers: [{ key: "Cache-Control", value: "no-store" }] },
    ];
  },
  async rewrites() {
    // Desenvolvimento: encaminha para a API FastAPI local.
    // Produção (Vercel): o vercel.json roteia /api/* para a função Python api/index.py antes do Next.js.
    return isDev ? [{ source: "/api/:path*", destination: `${apiOrigin}/api/:path*` }] : [];
  },
};

export default nextConfig;
