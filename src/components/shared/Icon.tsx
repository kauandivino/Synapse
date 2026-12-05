/**
 * Ícones em traço (24×24, cor do texto). Desenhados à mão para não depender de pacote externo e para
 * renderizar igual em qualquer aparelho (emoji muda de sistema para sistema). Sempre decorativos:
 * o texto ao lado diz o que o ícone mostra.
 */

import type { ReactNode } from "react";

const PATHS: Record<string, ReactNode> = {
  // direitos
  protecao: <path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6l7-3z M9 12l2 2 4-4" />,
  casa: <path d="M3 11l9-7 9 7 M5 10v10h14V10 M10 20v-6h4v6" />,
  filhos: (
    <>
      <circle cx="8" cy="6" r="2.4" />
      <circle cx="16.5" cy="9" r="2" />
      <path d="M4 20v-4a4 4 0 018 0v4 M13 20v-3a3.5 3.5 0 017 0v3" />
    </>
  ),
  justica: <path d="M12 4v16 M8 20h8 M5 7h14 M5 7l-3 6h6z M19 7l-3 6h6z M12 4v3" />,
  dinheiro: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 6.5v11 M15 9.5c0-1-1.3-1.8-3-1.8s-3 .8-3 1.8 1.3 1.6 3 1.9 3 .9 3 1.9-1.3 1.8-3 1.8-3-.8-3-1.8" />
    </>
  ),
  trabalho: (
    <>
      <rect x="3" y="7" width="18" height="13" rx="2" />
      <path d="M9 7V5a1 1 0 011-1h4a1 1 0 011 1v2 M3 13h18" />
    </>
  ),
  escola: <path d="M4 19V5a2 2 0 012-2h13v16H6a2 2 0 00-2 2 2 2 0 002 2h13 M8 7h7 M8 10.5h5" />,
  saude: <path d="M12 20s-7-4.4-7-10a4 4 0 017-2.6A4 4 0 0119 10c0 5.6-7 10-7 10z M9.5 11h5 M12 8.5v5" />,
  documento: <path d="M14 3H6a1 1 0 00-1 1v16a1 1 0 001 1h12a1 1 0 001-1V8z M14 3v5h5 M8 13h8 M8 17h6" />,
  alerta: <path d="M12 3.5l9.5 16.5h-19z M12 10v4.5 M12 17.5v.01" />,
  pessoa: (
    <>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21a8 8 0 0116 0" />
    </>
  ),
  celular: (
    <>
      <rect x="7" y="2.5" width="10" height="19" rx="2" />
      <path d="M11 18.5h2" />
    </>
  ),
  // formas de violência
  fisica: (
    <path d="M8 13V5.5a1.5 1.5 0 013 0V11 M11 10.5V4.5a1.5 1.5 0 013 0V11 M14 11V6a1.5 1.5 0 013 0v8a7 7 0 01-7 7H9.5A5.5 5.5 0 014.6 18l-1.3-2.9a1.5 1.5 0 012.6-1.5L8 16" />
  ),
  psicologica: <path d="M7 17a4 4 0 01-.6-8A5.5 5.5 0 0117 8a4.5 4.5 0 01.5 9z M9 20.5l1-2 M13 20.5l1-2 M17 20.5l1-2" />,
  sexual: (
    <>
      <rect x="5" y="11" width="14" height="10" rx="2" />
      <path d="M8 11V7a4 4 0 018 0v4 M12 15v2" />
    </>
  ),
  patrimonial: <path d="M3 8h15a3 3 0 013 3v6a2 2 0 01-2 2H5a2 2 0 01-2-2z M3 8l12-4 1 4 M16.5 13.5h2" />,
  moral: <path d="M4 5h16v11H9l-5 4z M8 9h8 M8 12h5" />,
  digital: (
    <>
      <rect x="7" y="2.5" width="10" height="19" rx="2" />
      <path d="M11 18.5h2 M9.5 7.5a3.5 3.5 0 015 0 M10.8 9.5a1.6 1.6 0 012.4 0" />
    </>
  ),
  vicaria: (
    <>
      <circle cx="9" cy="7.5" r="3" />
      <circle cx="17" cy="10" r="2.2" />
      <path d="M3 20a6 6 0 0112 0 M14.5 20a4.5 4.5 0 016.5-4" />
    </>
  ),
  // rede de apoio
  bolsa: (
    <>
      <rect x="4" y="8" width="16" height="12" rx="2" />
      <path d="M9 8V6a3 3 0 016 0v2 M4 13h16" />
    </>
  ),
  relogio: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3.2 2" />
    </>
  ),
  maos: <path d="M3 13l4-4 3 1 3-3 4 1 4 4 M7 9l5 5a1.6 1.6 0 01-2.3 2.3L7 13.5 M10 16.5l1.5 1.5a1.6 1.6 0 002.3-2.3 M13.8 15.7l.7.7a1.6 1.6 0 002.3-2.3L13 10" />,
  telefone: <path d="M5 4h4l2 5-2.5 1.5a11 11 0 005 5L15 13l5 2v4a2 2 0 01-2 2A16 16 0 013 6a2 2 0 012-2z" />,
  recibo: <path d="M6 3h12v18l-3-2-3 2-3-2-3 2z M9 8h6 M9 11.5h6 M9 15h4" />,
  copiar: (
    <>
      <rect x="9" y="9" width="11" height="11" rx="2" />
      <path d="M5 15V5a1 1 0 011-1h10" />
    </>
  ),
  limpar: <path d="M4 7h16 M9 7V4h6v3 M6 7l1 13h10l1-13 M10 11v6 M14 11v6" />,
  cadeado: (
    <>
      <rect x="5" y="11" width="14" height="10" rx="2" />
      <path d="M8 11V7a4 4 0 018 0v4" />
    </>
  ),
  // abas
  agora: (
    <>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="4" />
      <path d="M12 12v.01" />
    </>
  ),
  entender: <path d="M9 18h6 M10 21h4 M12 3a6 6 0 00-3.8 10.6c.6.6.8 1.4.8 2.4h6c0-1 .3-1.8.8-2.4A6 6 0 0012 3z" />,
  agir: (
    <>
      <circle cx="6" cy="18" r="2" />
      <circle cx="18" cy="6" r="2" />
      <path d="M8 18h7a3 3 0 000-6H9a3 3 0 010-6h7" />
    </>
  ),
  rede: <path d="M12 20s-7-4.4-7-10a4 4 0 017-2.6A4 4 0 0119 10c0 5.6-7 10-7 10z" />,
  contar: <path d="M12 5v14 M5 12h14" />,
  seta_esq: <path d="M15 5l-7 7 7 7" />,
  seta_dir: <path d="M9 5l7 7-7 7" />,
  imprimir: (
    <>
      <path d="M7 9V3h10v6 M7 17H5a2 2 0 01-2-2v-4a2 2 0 012-2h14a2 2 0 012 2v4a2 2 0 01-2 2h-2" />
      <rect x="7" y="14" width="10" height="7" />
    </>
  ),
};

export type IconName = keyof typeof PATHS;

export function Icon({ name, size = 22, className }: { name: string; size?: number; className?: string }) {
  const shape = PATHS[name] ?? PATHS.documento;
  return (
    <svg
      className={`icon ${className ?? ""}`}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {shape}
    </svg>
  );
}
