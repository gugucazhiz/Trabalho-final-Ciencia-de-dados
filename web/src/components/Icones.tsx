// Ícones de traço (16px, currentColor). Sempre acompanhados de texto: nunca carregam sentido sozinhos.
import type { SVGProps } from "react";

type P = SVGProps<SVGSVGElement>;
const base = (p: P) => ({
  width: 16, height: 16, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor",
  strokeWidth: 2, strokeLinecap: "round" as const, strokeLinejoin: "round" as const, "aria-hidden": true, ...p,
});

export const IconeLivro = (p: P) => (
  <svg {...base(p)}><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5z" /><path d="M4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5" /></svg>
);
export const IconeFrasco = (p: P) => (
  <svg {...base(p)}><path d="M9 3h6M10 3v6L4.5 19a1.5 1.5 0 0 0 1.3 2h12.4a1.5 1.5 0 0 0 1.3-2L14 9V3" /></svg>
);
export const IconeMaos = (p: P) => (
  <svg {...base(p)}><path d="M11 17l2 2a1 1 0 0 0 1.4 0l4.6-4.6a2 2 0 0 0 0-2.8L15 8l-3 3-1.5-1.5L13 7l-1-1-6 6 1 1" /><path d="M3 12l3-3M21 12l-3-3" /></svg>
);
export const IconeTriangulo = (p: P) => (
  <svg {...base(p)}><path d="M12 3l9 16H3z" /></svg>
);
export const IconeCapelo = (p: P) => (
  <svg {...base(p)}><path d="M22 10L12 5 2 10l10 5 10-5z" /><path d="M6 12v5c3 2 9 2 12 0v-5" /></svg>
);
export const IconeOlho = (p: P) => (
  <svg {...base(p)}><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></svg>
);
export const IconeBroto = (p: P) => (
  <svg {...base(p)}><path d="M12 22V11" /><path d="M12 11C12 7 9 4 4 4c0 5 3 7 8 7zM12 13c0-3 2.5-5.5 7-5.5 0 4-2.5 5.5-7 5.5z" /></svg>
);
export const IconePasta = (p: P) => (
  <svg {...base(p)}><rect x="3" y="7" width="18" height="13" rx="2" /><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" /></svg>
);
export const IconeAviao = (p: P) => (
  <svg {...base(p)}><path d="M10 13L3 10l1-2 8 2 5-5a2 2 0 0 1 3 3l-5 5 2 8-2 1-3-7" /></svg>
);
export const IconeCoracao = (p: P) => (
  <svg {...base(p)}><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8z" /></svg>
);
export const IconeSaida = (p: P) => (
  <svg {...base(p)}><path d="M15 3h6v6M10 14L21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" /></svg>
);
export const IconeX = (p: P) => (
  <svg {...base(p)}><path d="M18 6L6 18M6 6l12 12" /></svg>
);
export const IconeLupa = (p: P) => (
  <svg {...base(p)}><circle cx="11" cy="11" r="7" /><path d="M21 21l-4.3-4.3" /></svg>
);
export const IconeCalculo = (p: P) => (
  <svg {...base(p)}><rect x="4" y="2" width="16" height="20" rx="2" /><path d="M8 6h8M8 11h2M14 11h2M8 15h2M14 15h2M8 19h2M14 19h2" /></svg>
);

export const ICONE_SELO: Record<string, (p: P) => React.ReactElement> = {
  DESTAQUE_ENSINO: IconeLivro,
  DESTAQUE_PESQUISA: IconeFrasco,
  DESTAQUE_EXTENSAO: IconeMaos,
  TRIPE_UNIVERSITARIO: IconeTriangulo,
  FORMADOR_CIENTISTAS: IconeCapelo,
  PERFIL_TRANSPARENTE: IconeOlho,
  INGRESSO_RECENTE: IconeBroto,
  GESTAO: IconePasta,
};
