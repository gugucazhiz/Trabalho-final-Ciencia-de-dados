import { RankingApp } from "@/components/RankingApp";

export default function Home() {
  return (
    <div className="grid gap-4">
      <div className="max-w-3xl">
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">Ranking dos Docentes da UFRN</h1>
        <p className="mt-2 text-sm leading-relaxed text-ink-2">
          Ensino (35%), pesquisa (30%), extensão (20%) e transparência (15%), calculados a partir dos dados abertos
          oficiais e normalizados dentro de cada departamento. Toda nota pode ser aberta e refeita, indicador por indicador.
        </p>
      </div>
      <RankingApp />
    </div>
  );
}
