// Biblioteca de símbolos "gravura em tinta preta": traço fino, hachura rala, sempre currentColor.
// São decoração: aria-hidden por padrão, e o significado vem sempre do texto ao lado.
import type { SVGProps } from "react";

type P = SVGProps<SVGSVGElement>;
const traco = (p: P, viewBox = "0 0 48 48") => ({
  width: 32, height: 32, viewBox, fill: "none", stroke: "currentColor", strokeWidth: 1.6,
  strokeLinecap: "round" as const, strokeLinejoin: "round" as const, "aria-hidden": true, focusable: false, ...p,
});

export const Capelo = (p: P) => (
  <svg {...traco(p)}>
    <path d="M4 18 24 9l20 9-20 9z" />
    <path d="M12 22v9c0 3 5.4 5.5 12 5.5S36 34 36 31v-9" />
    <path d="M14 23v7M18 25v7M22 26v7M26 26v7M30 25v7M34 23v7" strokeWidth={0.8} />
    <path d="M40 20v12" /><circle cx="40" cy="34" r="1.8" />
  </svg>
);

export const Livro = (p: P) => (
  <svg {...traco(p)}>
    <path d="M24 12c-5-3-12-3.5-18-2v26c6-1.5 13-1 18 2 5-3 12-3.5 18-2V10c-6-1.5-13-1-18 2z" />
    <path d="M24 12v26" />
    <path d="M10 16c3.5-.6 7-.4 10 .8M10 21c3.5-.6 7-.4 10 .8M10 26c3.5-.6 7-.4 10 .8M28 16.8c3-1.2 6.5-1.4 10-.8M28 21.8c3-1.2 6.5-1.4 10-.8M28 26.8c3-1.2 6.5-1.4 10-.8" strokeWidth={1} />
  </svg>
);

export const Pena = (p: P) => (
  <svg {...traco(p)}>
    <path d="M40 5C29 8 21 18 18 32l4 1c6-6 13-15 18-28z" />
    <path d="M38 9 20 31M33 12l-3 7M29 17l-2 6M25 22l-1.5 5" strokeWidth={0.9} />
    <path d="M18 32l-2 6" />
    <rect x="8" y="34" width="12" height="9" rx="2" />
    <path d="M8 37h12" strokeWidth={0.9} />
    <path d="M10 39.5h8M10 41.5h8" strokeWidth={0.6} />
  </svg>
);

export const Coruja = (p: P) => (
  <svg {...traco(p)}>
    <path d="M12 10l5 5M36 10l-5 5" />
    <path d="M12 10c-3 8-3 17 0 24 3 6 8 9 12 9s9-3 12-9c3-7 3-16 0-24-3 2-7 3-12 3s-9-1-12-3z" />
    <circle cx="18" cy="21" r="5" /><circle cx="30" cy="21" r="5" />
    <circle cx="18" cy="21" r="1.6" fill="currentColor" /><circle cx="30" cy="21" r="1.6" fill="currentColor" />
    <path d="M24 24l-2 3h4z" />
    <path d="M17 31c2 1.6 4.4 2.4 7 2.4s5-.8 7-2.4M18 35c2 1.2 4 1.8 6 1.8s4-.6 6-1.8" strokeWidth={0.9} />
  </svg>
);

export const Compasso = (p: P) => (
  <svg {...traco(p)}>
    <circle cx="24" cy="7" r="2.6" />
    <path d="M23 9.5 12 41M25 9.5 36 41" />
    <path d="M14 33c6.5 3 13.5 3 20 0" />
    <path d="M12 41l-1 3M36 41l1 3" strokeWidth={1} />
  </svg>
);

export const Ampulheta = (p: P) => (
  <svg {...traco(p)}>
    <path d="M12 5h24M12 43h24" strokeWidth={2.2} />
    <path d="M15 5c0 9 9 12 9 19s-9 10-9 19M33 5c0 9-9 12-9 19s9 10 9 19" />
    <path d="M18 39c2-3 4-4.5 6-4.5s4 1.5 6 4.5z" fill="currentColor" stroke="none" />
    <path d="M24 26v7" strokeWidth={0.8} strokeDasharray="1 1.6" />
  </svg>
);

export const Globo = (p: P) => (
  <svg {...traco(p)}>
    <circle cx="24" cy="21" r="15" />
    <ellipse cx="24" cy="21" rx="6.5" ry="15" />
    <path d="M9 21h30M11 13.5h26M11 28.5h26" strokeWidth={1} />
    <path d="M24 36v5M16 43h16" />
  </svg>
);

export const Pergaminho = (p: P) => (
  <svg {...traco(p)}>
    <path d="M14 8h22a4 4 0 0 1 4 4v1h-6" />
    <path d="M14 8a4 4 0 0 0-4 4v24" />
    <path d="M34 12v26a4 4 0 0 1-4 4H10a4 4 0 0 1 0-8h16" />
    <path d="M17 16h12M17 21h12M17 26h10" strokeWidth={1} />
  </svg>
);

export const Louro = (p: P) => (
  <svg {...traco(p)}>
    <path d="M17 42C8 36 6 24 11 12M31 42c9-6 11-18 6-30" />
    {[[11, 15], [9.6, 21], [9.4, 27], [10.6, 33], [13.2, 38.4]].map(([x, y], i) => (
      <g key={i}>
        <path d={`M${x} ${y}c-4-1-5.5-3.5-5.5-6 3 .3 5 2 5.5 6z`} fill="currentColor" fillOpacity={0.15} />
        <path d={`M${x} ${y}c3-2.5 3.5-5.5 2.6-7.5-2.6 1.2-3.4 3.8-2.6 7.5z`} fill="currentColor" fillOpacity={0.15} />
        <path d={`M${48 - x} ${y}c4-1 5.5-3.5 5.5-6-3 .3-5 2-5.5 6z`} fill="currentColor" fillOpacity={0.15} />
        <path d={`M${48 - x} ${y}c-3-2.5-3.5-5.5-2.6-7.5 2.6 1.2 3.4 3.8 2.6 7.5z`} fill="currentColor" fillOpacity={0.15} />
      </g>
    ))}
    <path d="M21 42l3-3 3 3" />
  </svg>
);

export const Estrela = (p: P) => (
  <svg {...traco(p)}>
    <path d="M24 4l5.9 12.4 13.6 1.7-10 9.3 2.6 13.5L24 34.3l-12.1 6.6 2.6-13.5-10-9.3 13.6-1.7z" fill="currentColor" />
  </svg>
);

/** Selo circular "por estudantes, para estudantes", em tinta. */
export function SeloEstudantes({ tamanho = 96, ...p }: P & { tamanho?: number }) {
  return (
    <svg width={tamanho} height={tamanho} viewBox="0 0 100 100" aria-hidden focusable={false} {...p}>
      <defs>
        <path id="selo-circulo" d="M50 50m-36 0a36 36 0 1 1 72 0a36 36 0 1 1-72 0" />
      </defs>
      <circle cx="50" cy="50" r="47" fill="none" stroke="currentColor" strokeWidth="1.6" />
      <circle cx="50" cy="50" r="44" fill="none" stroke="currentColor" strokeWidth="0.6" />
      <circle cx="50" cy="50" r="27" fill="none" stroke="currentColor" strokeWidth="1.2" />
      <text fill="currentColor" fontSize="8.6" letterSpacing="1.6" style={{ fontFamily: "var(--font-rotulo)" }}>
        <textPath href="#selo-circulo" startOffset="0">POR ESTUDANTES ★ PARA ESTUDANTES ★</textPath>
      </text>
      <g transform="translate(29 29) scale(0.875)" stroke="currentColor" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
        <path d="M4 18 24 9l20 9-20 9z" />
        <path d="M12 22v9c0 3 5.4 5.5 12 5.5S36 34 36 31v-9" />
        <path d="M40 20v12" />
      </g>
    </svg>
  );
}

/** Gravura de abertura: frontão clássico com raios, colunas caneladas. */
export function Templo(p: P) {
  const colunas = [62, 142, 222, 302, 382, 462];
  return (
    <svg viewBox="0 0 560 220" fill="none" stroke="currentColor" strokeLinecap="round" aria-hidden focusable={false} {...p}>
      {/* raios */}
      <g strokeWidth="1" opacity="0.8">
        {[-60, -40, -22, -8, 8, 22, 40, 60].map((a) => {
          const r = (a * Math.PI) / 180;
          return <line key={a} x1={280 + Math.sin(r) * 150} y1={40 - Math.cos(r) * 30 + 20} x2={280 + Math.sin(r) * 420} y2={60 - Math.cos(r) * 90} />;
        })}
        <line x1="0" y1="55" x2="120" y2="80" /><line x1="560" y1="55" x2="440" y2="80" />
      </g>
      {/* frontão */}
      <path d="M100 80 280 10l180 70z" fill="var(--surface)" strokeWidth="2.4" />
      <path d="M135 74 280 19l145 55z" strokeWidth="1.2" />
      <defs><clipPath id="templo-frontao"><path d="M135 74 280 19l145 55z" /></clipPath></defs>
      <g strokeWidth="0.8" clipPath="url(#templo-frontao)">
        {Array.from({ length: 48 }, (_, i) => <line key={i} x1={100 + i * 8} y1="80" x2={140 + i * 8} y2="10" />)}
      </g>
      <circle cx="280" cy="52" r="15" fill="var(--surface)" strokeWidth="2" />
      <circle cx="280" cy="52" r="10" strokeWidth="1" />
      {/* entablamento */}
      <rect x="92" y="80" width="376" height="12" fill="var(--surface)" strokeWidth="2" />
      <rect x="92" y="92" width="376" height="10" fill="var(--surface)" strokeWidth="1.6" />
      {/* colunas */}
      {colunas.map((x) => (
        <g key={x}>
          <rect x={x - 2} y="102" width="40" height="8" fill="var(--surface)" strokeWidth="1.6" />
          <rect x={x + 2} y="110" width="32" height="5" strokeWidth="1.2" />
          <g strokeWidth="1.1">
            {[0, 5, 10, 15, 20, 25, 30].map((dx) => <line key={dx} x1={x + 3 + dx} y1="116" x2={x + 3 + dx} y2="212" />)}
          </g>
        </g>
      ))}
      <line x1="40" y1="214" x2="520" y2="214" strokeWidth="2" />
    </svg>
  );
}

/** Proporções: figura em círculo e quadrado (metodologia, pesos das dimensões). */
export function Vitruviano(p: P) {
  return (
    <svg viewBox="0 0 200 200" fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" aria-hidden focusable={false} {...p}>
      <circle cx="100" cy="104" r="88" strokeWidth="1.6" />
      <rect x="34" y="38" width="132" height="146" strokeWidth="1.6" />
      <path d="M34 104h132" strokeWidth="0.6" />
      <circle cx="100" cy="52" r="10" fill="currentColor" />
      <path d="M100 62v62" strokeWidth="2.6" />
      <path d="M36 72l64 6 64-6M44 92l56-14 56 14" strokeWidth="2" />
      <path d="M100 124l-22 58M100 124l22 58M100 124l-38 50M100 124l38 50" strokeWidth="2" />
    </svg>
  );
}

/** Brasão com coruja e capelo. */
export function Brasao(p: P) {
  return (
    <svg viewBox="0 0 160 200" fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" aria-hidden focusable={false} {...p}>
      <path d="M38 60h84v62c0 34-24 54-42 64-18-10-42-30-42-64z" strokeWidth="2.4" />
      <path d="M46 68h68v54c0 28-20 45-34 54-14-9-34-26-34-54z" strokeWidth="1" />
      <g transform="translate(46 26) scale(1.4)" strokeWidth="1.6">
        <path d="M4 18 24 9l20 9-20 9z" fill="var(--surface)" /><path d="M12 22v7c0 3 5.4 5 12 5s12-2 12-5v-7" /><path d="M40 20v10" />
      </g>
      <g transform="translate(56 92)" strokeWidth="1.6">
        <path d="M4 4l6 6M44 4l-6 6" />
        <path d="M6 6c-3 8-3 17 0 24 3 6 9 9 18 9s15-3 18-9c3-7 3-16 0-24-4 2-10 3-18 3S10 8 6 6z" />
        <circle cx="16" cy="18" r="6" /><circle cx="32" cy="18" r="6" />
        <circle cx="16" cy="18" r="2" fill="currentColor" /><circle cx="32" cy="18" r="2" fill="currentColor" />
        <path d="M24 22l-2.5 4h5z" />
      </g>
      <path d="M34 100c-12 16-10 40 6 58M126 100c12 16 10 40-6 58" strokeWidth="1.4" />
    </svg>
  );
}

/** Faixa de gravura do rodapé: livros, colunas e colinas, em papel sobre tinta. */
export function FaixaGravura(p: P) {
  return (
    <svg viewBox="0 0 1200 70" preserveAspectRatio="xMidYMax slice" fill="none" stroke="currentColor" strokeLinecap="round" aria-hidden focusable={false} {...p}>
      <path d="M0 58c120-22 220-26 340-12s230 16 360-4 260-18 500 4" strokeWidth="1.4" />
      <path d="M0 64c160-10 300-12 460-4s330 8 520-2 160-4 220 0" strokeWidth="0.8" />
      {Array.from({ length: 40 }, (_, i) => <path key={i} d={`M${i * 30 + 6} 66l10-8`} strokeWidth="0.6" />)}
      {/* livros empilhados */}
      <g strokeWidth="1.4">
        <rect x="120" y="34" width="70" height="9" /><rect x="126" y="25" width="60" height="9" /><rect x="118" y="43" width="78" height="9" />
      </g>
      {/* templo pequeno */}
      <g strokeWidth="1.4" transform="translate(540 6)">
        <path d="M0 18 60 0l60 18z" /><rect x="0" y="18" width="120" height="5" />
        {[6, 30, 54, 78, 102].map((x) => <path key={x} d={`M${x} 23v26M${x + 10} 23v26`} />)}
        <path d="M-6 50h132" />
      </g>
      {/* capelo e pena */}
      <g strokeWidth="1.4" transform="translate(930 14) scale(0.9)">
        <path d="M4 18 24 9l20 9-20 9z" /><path d="M12 22v9c0 3 5.4 5.5 12 5.5S36 34 36 31v-9" /><path d="M40 20v12" />
      </g>
      <g strokeWidth="1.3" transform="translate(1040 8)">
        <path d="M40 5C29 8 21 18 18 32l4 1c6-6 13-15 18-28z" /><path d="M18 32l-2 6" />
      </g>
    </svg>
  );
}
