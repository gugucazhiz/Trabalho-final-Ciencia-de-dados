// Estrelas em vermelho de carimbo (o amarelo é da dimensão Transparência).
export function Estrelas({ n, tamanho = 16 }: { n: number | null; tamanho?: number }) {
  if (n == null) return null;
  return (
    <span className="inline-flex gap-[2px] text-stamp" role="img" aria-label={`${n} de 5 estrelas`}>
      {[1, 2, 3, 4, 5].map((i) => (
        <svg key={i} width={tamanho} height={tamanho} viewBox="0 0 24 24" aria-hidden>
          <path
            d="M12 2.2l2.95 6.2 6.8.85-5 4.65 1.3 6.75L12 17.3l-6.05 3.35 1.3-6.75-5-4.65 6.8-.85z"
            fill={i <= n ? "currentColor" : "none"}
            stroke={i <= n ? "currentColor" : "var(--ink-2)"}
            strokeWidth={1.3}
            strokeLinejoin="round"
          />
        </svg>
      ))}
    </span>
  );
}

/** "5★ EXCELÊNCIA", em rótulo condensado vermelho. */
export function RotuloEstrelas({ n, rotulo, className = "" }: { n: number | null; rotulo: string | null; className?: string }) {
  if (n == null) return null;
  return <span className={`rotulo text-[11px] font-semibold text-stamp ${className}`}>{n}★ {rotulo}</span>;
}
