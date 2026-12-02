// Estrelas em tinta de texto (não em cor de série: o amarelo já é a dimensão Transparência).
export function Estrelas({ n, rotulo, tamanho = 16 }: { n: number | null; rotulo?: string | null; tamanho?: number }) {
  if (n == null) {
    return <span className="text-xs text-ink-2">Sem classificação</span>;
  }
  return (
    <span className="inline-flex items-center gap-1.5" aria-label={`${n} de 5 estrelas${rotulo ? `, ${rotulo}` : ""}`} role="img">
      <span className="inline-flex" aria-hidden>
        {[1, 2, 3, 4, 5].map((i) => (
          <svg key={i} width={tamanho} height={tamanho} viewBox="0 0 24 24">
            <path
              d="M12 2.5l2.9 6 6.6.8-4.9 4.6 1.3 6.5L12 17.2l-5.9 3.2 1.3-6.5L2.5 9.3l6.6-.8z"
              fill={i <= n ? "var(--ink)" : "none"}
              stroke={i <= n ? "var(--ink)" : "var(--axis)"}
              strokeWidth={1.5}
              strokeLinejoin="round"
            />
          </svg>
        ))}
      </span>
      {rotulo && <span className="text-xs font-medium text-ink-2">{rotulo}</span>}
    </span>
  );
}
