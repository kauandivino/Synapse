/**
 * Ornamentos da marca: mosaico de blocos com desenhos em traço (gráfico, pizza, triângulos, hachuras,
 * rabiscos) e um perfil estilizado em recorte. Tudo em SVG próprio — sem fotos de pessoas reais (num
 * contexto de violência doméstica, retratar alguém identificável seria sensível) e sem pedidos a terceiros.
 * Decorativo: escondido de leitores de tela.
 */

const C = {
  plum950: "#1d0e31",
  plum900: "#2b1645",
  plum700: "#4c2a75",
  lilac500: "#9d72d4",
  lilac400: "#b493e2",
  lilac300: "#cbb2ee",
  lilac200: "#e2d3f6",
  pink400: "#f19ccd",
  pink300: "#f7bddd",
  peri500: "#4b5fd0",
  peri400: "#6f80e0",
  cream: "#f1ebe3",
};

function Hatch({ id, color, gap = 7, width = 1.6 }: { id: string; color: string; gap?: number; width?: number }) {
  return (
    <pattern id={id} width={gap} height={gap} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <line x1="0" y1="0" x2="0" y2={gap} stroke={color} strokeWidth={width} />
    </pattern>
  );
}

/** Mosaico principal (tela inicial). */
export function MosaicArt({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 400 440" aria-hidden="true" focusable="false">
      <defs>
        <Hatch id="mz-hatch-plum" color={C.plum900} />
        <Hatch id="mz-hatch-cream" color={C.cream} gap={8} width={2} />
        <pattern id="mz-dots" width="5" height="5" patternUnits="userSpaceOnUse">
          <circle cx="2.5" cy="2.5" r="1.05" fill="#fff" opacity="0.22" />
        </pattern>
        <linearGradient id="mz-skin" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#a39aab" />
          <stop offset="1" stopColor="#6d6378" />
        </linearGradient>
        <clipPath id="mz-face">
          <path d={PROFILE} />
          <circle cx="94" cy="186" r="36" />
        </clipPath>
      </defs>

      {/* blocos */}
      <rect x="0" y="0" width="96" height="96" fill={C.lilac300} />
      <path d="M14 82 L40 34 L58 66 L70 46 L86 82 Z" fill="none" stroke={C.plum900} strokeWidth="2.2" strokeLinejoin="round" />
      <path d="M40 34 L48 82" stroke={C.plum900} strokeWidth="1.4" />
      <rect x="96" y="0" width="92" height="58" fill="url(#mz-hatch-plum)" opacity="0.55" />
      <rect x="196" y="22" width="78" height="74" fill={C.lilac400} />
      <path d="M206 86 L222 44 L230 70 L246 34 L254 62 L266 40" fill="none" stroke={C.plum900} strokeWidth="1.8" strokeLinejoin="round" />
      <rect x="284" y="12" width="108" height="150" fill={C.cream} />
      {[40, 52, 64, 120, 132, 144].map((y) => (
        <line key={y} x1="296" x2="380" y1={y} y2={y} stroke={C.plum900} strokeWidth="1" opacity="0.5" />
      ))}
      <polyline points="298,106 318,82 334,96 352,70 366,88 380,74" fill="none" stroke={C.plum900} strokeWidth="2.6" strokeLinejoin="round" />
      <rect x="0" y="96" width="58" height="132" fill={C.peri500} />
      <path d="M10 130 C 30 112, 46 150, 22 160 C 4 168, 40 190, 48 176" fill="none" stroke={C.cream} strokeWidth="1.6" opacity="0.8" />
      <rect x="246" y="168" width="112" height="78" fill={C.pink300} />
      <path d="M258 226 L290 188 L298 214 L330 178 L338 204 L350 190" fill="none" stroke={C.plum900} strokeWidth="1.8" strokeLinejoin="round" />
      <path d="M262 236 L300 200" stroke={C.plum900} strokeWidth="1.2" />
      <rect x="300" y="252" width="100" height="92" fill="url(#mz-hatch-plum)" opacity="0.35" />
      <rect x="300" y="252" width="100" height="92" fill={C.lilac200} opacity="0.75" />
      <rect x="0" y="298" width="92" height="84" fill={C.lilac400} />
      {[10, 18, 26, 34].map((r) => (
        <circle key={r} cx="34" cy="340" r={r} fill="none" stroke={C.plum900} strokeWidth="1.3" opacity="0.7" />
      ))}
      <rect x="36" y="382" width="118" height="58" fill="url(#mz-hatch-plum)" opacity="0.45" />
      <rect x="256" y="346" width="108" height="94" fill={C.cream} />
      <circle cx="310" cy="393" r="32" fill={C.lilac500} stroke={C.plum900} strokeWidth="2" />
      <path d="M310 393 L310 361 A32 32 0 0 1 340 402 Z" fill={C.cream} stroke={C.plum900} strokeWidth="2" strokeLinejoin="round" />
      <rect x="164" y="388" width="84" height="52" fill={C.peri400} />

      {/* perfil em recorte: sombra deslocada, figura em meio-tom, cabelo, orelha, olho fechado */}
      <g transform="translate(7 5)" opacity="0.35">
        <path d={PROFILE} fill={C.plum950} />
        <circle cx="94" cy="186" r="36" fill={C.plum950} />
      </g>
      <g clipPath="url(#mz-face)">
        <rect x="60" y="120" width="240" height="320" fill="url(#mz-skin)" />
        <path d={HAIR} fill="#2f2738" />
        <circle cx="94" cy="186" r="36" fill="#2f2738" />
        <rect x="60" y="120" width="240" height="320" fill="url(#mz-dots)" />
      </g>
      <ellipse cx="180" cy="266" rx="9" ry="15" fill="#8e8499" stroke="#4a4153" strokeWidth="1.2" />
      <circle cx="181" cy="285" r="3" fill="none" stroke="#e9e4ee" strokeWidth="1.3" />
      <path d="M238 232 Q 248 239 258 232" fill="none" stroke="#2f2738" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M234 216 Q 247 209 259 214" fill="none" stroke="#2f2738" strokeWidth="2.4" strokeLinecap="round" />
      <path d="M272 300 Q 268 302 264 300" fill="none" stroke="#4a4153" strokeWidth="1.6" strokeLinecap="round" />

      {/* rabiscos à frente, como caneta sobre a colagem */}
      <path
        d="M196 420 C 214 380, 250 392, 232 410 C 214 428, 258 438, 272 402 C 282 376, 246 372, 262 352"
        fill="none"
        stroke={C.plum950}
        strokeWidth="1.6"
        strokeLinecap="round"
        opacity="0.75"
      />
      <path d="M118 60 C 150 20, 170 70, 140 82 C 120 90, 168 104, 176 70" fill="none" stroke={C.plum950} strokeWidth="1.4" opacity="0.6" />
    </svg>
  );
}

const PROFILE =
  "M108 440 C 110 400, 118 372, 122 350 C 96 336, 78 300, 78 258 C 78 205, 104 160, 150 146 C 196 132, 238 150, 252 186 " +
  "C 258 202, 258 214, 262 226 C 266 238, 276 250, 284 262 C 287 268, 284 272, 276 273 C 274 280, 280 286, 279 291 " +
  "C 277 296, 271 297, 272 301 C 276 307, 274 313, 266 316 C 266 326, 262 336, 252 340 C 238 344, 222 344, 214 348 " +
  "C 212 378, 222 410, 238 440 Z";

const HAIR =
  "M222 152 C 186 134, 132 138, 104 162 C 82 186, 76 224, 80 256 C 84 292, 100 320, 124 338 C 128 312, 140 294, 158 282 " +
  "C 166 264, 164 240, 172 222 C 182 196, 200 172, 222 152 Z";

/** Faixa de blocos coloridos (sob a barra superior). */
export function MosaicStrip() {
  const tiles = [C.lilac400, C.pink300, C.peri500, C.cream, C.lilac300, C.pink400, C.plum700, C.lilac200, C.peri400, C.pink300];
  return (
    <div className="mosaic-strip" aria-hidden="true">
      {tiles.map((color, i) => (
        <span key={i} style={{ background: color, flexGrow: (i % 3) + 1 }} />
      ))}
    </div>
  );
}

/** Ornamento de canto (cartões de destaque): três blocos e um traço. */
export function TileCorner({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 120 96" aria-hidden="true" focusable="false">
      <defs>
        <Hatch id="tc-hatch" color={C.plum900} gap={6} width={1.3} />
      </defs>
      <rect x="40" y="0" width="80" height="48" fill={C.lilac300} />
      <rect x="0" y="48" width="56" height="48" fill={C.pink300} />
      <rect x="56" y="48" width="64" height="48" fill="url(#tc-hatch)" opacity="0.4" />
      <polyline points="50,38 66,20 78,30 94,12 110,24" fill="none" stroke={C.plum900} strokeWidth="2" strokeLinejoin="round" />
      <circle cx="28" cy="72" r="12" fill="none" stroke={C.plum900} strokeWidth="1.5" />
      <path d="M28 72 L28 60 A12 12 0 0 1 40 72 Z" fill={C.plum900} />
    </svg>
  );
}

/** Anéis concêntricos (selo decorativo). */
export function RingBadge({ className, label }: { className?: string; label: string }) {
  return (
    <svg className={className} viewBox="0 0 120 120" aria-hidden="true" focusable="false">
      {[56, 48, 40].map((r) => (
        <circle key={r} cx="60" cy="60" r={r} fill="none" stroke={C.pink400} strokeWidth="2" />
      ))}
      <text x="60" y="66" textAnchor="middle" fill={C.pink400} fontSize="17" fontWeight="700" fontFamily="var(--font-head)" letterSpacing="2">
        {label}
      </text>
    </svg>
  );
}
