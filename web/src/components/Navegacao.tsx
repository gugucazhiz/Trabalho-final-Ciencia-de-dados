"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const ITENS = [
  { href: "/", rotulo: "Ranking", rota: "/" },
  { href: "/metodologia/", rotulo: "Como calculamos", rota: "/metodologia/" },
  { href: "/metodologia/#indicadores", rotulo: "Indicadores" },
  { href: "/metodologia/#fontes", rotulo: "Fontes" },
  { href: "/metodologia/#limitacoes", rotulo: "Limitações" },
  { href: "/metodologia/#privacidade", rotulo: "Privacidade" },
];

export function Navegacao() {
  const atual = usePathname();
  const normal = atual.endsWith("/") ? atual : `${atual}/`;
  return (
    <nav aria-label="Principal" className="filete-grosso-fino border-b-[3px] border-double border-ouro">
      <ul className="flex flex-wrap justify-center gap-x-1 gap-y-0 py-1.5">
        {ITENS.map((i) => {
          const ativo = i.rota != null && normal === i.rota;
          return (
            <li key={i.href}>
              <Link
                href={i.href}
                aria-current={ativo ? "page" : undefined}
                className={`versalete inline-block px-3 py-2 text-[13px] font-bold tracking-[0.12em] uppercase hover:underline sm:px-4 ${ativo ? "underline decoration-2 underline-offset-[6px]" : ""}`}
              >
                {i.rotulo}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
