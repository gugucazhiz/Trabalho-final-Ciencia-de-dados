"""Orquestrador do ETL do Ranking dos Docentes da UFRN.

Uso:
  python -m ranking_etl.pipeline --fonte simulada
  python -m ranking_etl.pipeline --fonte real [--coletar-digital] [--periodo-final 20252]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from . import curadoria as cur
from . import disciplinas as dsc
from . import digital as dig
from . import identidade as idt
from . import indicadores as ind
from .config import (CATEGORIAS_EXCLUIDAS_REGEX, DIMENSOES, INDICADORES, METODOLOGIA, SELOS,
                     VINCULOS_QUADRO, Metodologia)
from .fontes import Insumos, baixar_insumos
from .limpeza import ler_csv, ler_varios, normalizar_texto
from .saida import (_limpar_json, agora_iso, aplicar_scd2, escrever_json, escrever_json_web, escrever_tabelas, json_publico,
                    nome_exibicao, tabelas_metodologia)
from .score import (aplicar_bonus_gestao, compor_score, estrelas, indice_confianca, normalizar_indicadores, posicoes,
                    rotulo_faixa, selos)
from .situacao import FLAGS, calcular_situacao, construir_dim_situacao, limites_janela
from .unidades import atribuir_grupos, construir_dim_unidade

RAIZ = Path(__file__).resolve().parents[2]


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def definir_universo(docentes: pd.DataFrame) -> pd.DataFrame:
    """Quadro permanente (inclui cedidos, que ficam inelegíveis)."""
    vinc = docentes["vinculo"].map(normalizar_texto)
    cat = docentes["categoria"].map(normalizar_texto).fillna("")
    u = docentes[vinc.isin(VINCULOS_QUADRO) & ~cat.str.contains(CATEGORIAS_EXCLUIDAS_REGEX)]
    return u.drop_duplicates("siape").copy()


def _observacoes(row, comp) -> str | None:
    c, codigo = comp, comp["codigo"]
    if codigo == "ENS_AVAL" and pd.isna(c["valor_bruto"]) and row["qtd_turmas"] == 0:
        return "Sem turmas na janela."
    if codigo == "ENS_AVAL" and row.get("ens_aval_imputada"):
        return "Sem avaliação respondida: assumida a média do grupo (neutro)."
    if codigo == "ENS_CARGA" and pd.isna(c["valor_bruto"]):
        if row["flag_cargo_gestao"]:
            return "Não se aplica: direção ou chefia."
        if row["semestres_disponiveis"] == 0:
            return "Não se aplica: afastado/licenciado em toda a janela."
    if codigo == "ENS_CARGA" and row["semestres_disponiveis"] < row["semestres_janela"]:
        return f"Dividido por {row['semestres_disponiveis']} semestres disponíveis (afastamento/licença)."
    if c["dimensao"] == "DIGITAL" and pd.isna(c["valor_bruto"]):
        return "Perfil público não coletado: dimensão desconsiderada e peso redistribuído."
    if pd.isna(c["valor_normalizado"]) and pd.notna(c["valor_bruto"]):
        return "Indicador não observado em nenhum docente do grupo de referência: desconsiderado."
    if row["grupo_nivel"] != "UNIDADE":
        return f"Normalizado pelo {row['grupo_nivel'].lower()} (unidade com poucos docentes)."
    return None


def executar(ins: Insumos, periodos: list[int], destino: Path, perfis: pd.DataFrame | None,
             met: Metodologia = METODOLOGIA, manuais: Path | None = None,
             dim_docente_anterior: pd.DataFrame | None = None, data_ref: date | None = None,
             descartes: Path | None = None, gerar_revisao: bool = True,
             confirmados_sigaa: Path | None = None, evidencias_sigaa: Path | None = None) -> dict:
    data_ref = data_ref or date.today()
    ini_j, fim_j = limites_janela(periodos)
    anos = (ini_j.year, fim_j.year)
    log(f"Janela: {periodos[0]}–{periodos[-1]} ({ini_j.date()} a {fim_j.date()})")

    # ---------------- cadastros ----------------
    docentes = ler_csv(ins.um("docentes"))
    pessoas = ler_csv(ins.um("pessoas"), usecols=["siape", "nome", "categoria", "situacao_servidor"])
    universo = definir_universo(docentes)
    pesquisadores = ler_csv(ins.um("pesquisadores"))
    hint = {int(a): int(b) for a, b in zip(pesquisadores["id_unidade"], pesquisadores["id_centro"])
            if pd.notna(a) and pd.notna(b)}
    lot = docentes[["id_unidade_lotacao", "lotacao"]].dropna().set_axis(["id_unidade", "nome"], axis=1)
    dim_u = construir_dim_unidade(ler_csv(ins.um("unidades")), ler_csv(ins.um("unidades_academicas")),
                                  lot, hint)
    universo["id_unidade_lotacao"] = pd.to_numeric(universo["id_unidade_lotacao"]).astype(int)
    dim_u = atribuir_grupos(dim_u, universo["id_unidade_lotacao"], met.min_docentes_grupo)
    g = dim_u.set_index("id_unidade")
    universo["id_centro"] = universo["id_unidade_lotacao"].map(g["id_centro"])
    universo["grupo_id"] = universo["id_unidade_lotacao"].map(g["id_grupo_normalizacao"])
    universo["grupo_nivel"] = universo["id_unidade_lotacao"].map(g["nivel_normalizacao"])
    sem_unidade = universo["grupo_id"].isna()
    universo.loc[sem_unidade, ["grupo_id", "grupo_nivel"]] = [605, "INSTITUICAO"]
    universo["grupo_id"] = universo["grupo_id"].astype(int)
    log(f"Universo: {len(universo)} docentes do quadro (de {len(docentes)} no cadastro)")

    cad = idt.construir_cadastro(docentes, pessoas, dim_u)

    # ---------------- identidade ----------------
    reg = idt.Registro()
    confirmados_ok = idt.aplicar_confirmados_sigaa(reg, confirmados_sigaa)
    manuais_ok = idt.aplicar_manuais(reg, manuais) | confirmados_ok
    for s in cad.mestre["siape"]:
        reg.vincular("SIAPE", s, s, "DIRETO", dataset="docentes")
    turmas = ind.ler_turmas(ins.turmas)
    avaliacoes = ler_csv(ins.um("avaliacoes"))
    av_p = pd.to_numeric(avaliacoes["ano"], errors="coerce") * 10 + pd.to_numeric(avaliacoes["periodo"], errors="coerce")
    avaliacoes = avaliacoes[av_p.isin(periodos)]
    idt.resolver_id_docente(reg, avaliacoes, turmas, cad, manuais_ok)

    bolsistas = ler_varios(ins.arquivos["bolsistas"])
    grupos = ler_csv(ins.um("grupos"))
    obs = pd.concat([
        pesquisadores[["id_servidor", "nome", "id_unidade"]].assign(dataset="pesquisadores"),
        bolsistas[["id_orientador", "orientador", "id_unidade"]].set_axis(
            ["id_servidor", "nome", "id_unidade"], axis=1).assign(dataset="bolsistas-de-iniciacao-cientifica"),
        grupos[["id_coordenador", "coordenador"]].set_axis(["id_servidor", "nome"], axis=1)
              .assign(id_unidade=np.nan, dataset="grupos-de-pesquisa"),
    ], ignore_index=True).drop_duplicates()
    idt.resolver_id_servidor(reg, ler_varios(ins.arquivos["projetos_ensino"]), obs, cad, manuais_ok)
    log("Identidade: crosswalk id_docente/id_servidor -> siape resolvido")

    # ---------------- situação funcional ----------------
    sit = calcular_situacao(universo, ler_varios(ins.arquivos["ausencias"],
                                                 usecols=["siape", "inicio", "fim", "tipo_ausencia"]),
                            ler_varios(ins.arquivos["funcoes"]), periodos, met)
    universo = universo.merge(sit.drop(columns=["data_admissao"]), on="siape", how="left")

    # ---------------- indicadores ----------------
    matriculados = ind.contar_matriculados(ins.matriculas)
    f_aval, i_ens, q_ens = ind.ensino(avaliacoes, turmas, matriculados, reg, universo, sit, periodos, met)
    carteira, f_ic, i_pesq, q_pesq = ind.pesquisa(pesquisadores, bolsistas, grupos, reg, universo, ini_j, fim_j)
    atividades = ler_varios(ins.arquivos["extensao"])
    dim_acao, f_ext, i_ext, q_ext = ind.extensao(atividades, cad, reg, universo, anos)
    f_dig, i_dig, q_dig = ind.digital(perfis, universo, met)
    log("Indicadores brutos calculados")

    brutos = pd.concat([i_ens, i_pesq, i_ext, i_dig], axis=1)
    componentes, stats = normalizar_indicadores(brutos, universo, met)
    notas, componentes = compor_score(componentes, met)

    # ---------------- fato_ranking ----------------
    r = universo.merge(notas, left_on="siape", right_index=True, how="left")
    r = r.merge(brutos, left_on="siape", right_index=True, how="left")
    r = r.merge(dim_u[["id_unidade", "nome_unidade", "sigla", "nome_centro", "sigla_centro"]],
                left_on="id_unidade_lotacao", right_on="id_unidade", how="left")
    r = aplicar_bonus_gestao(r, met)
    r["estrelas"] = estrelas(r["score_final"]).where(r["flag_elegivel_ranking"]).astype("Int64")
    r["classificacao"] = r["estrelas"].map(lambda e: None if pd.isna(e) else rotulo_faixa(int(e)))
    r = posicoes(r)
    r["indice_confianca"] = indice_confianca(r)
    r["nome_exibicao"] = r["nome"].map(nome_exibicao)
    sel = selos(r)
    log(f"Score calculado: {r['score_final'].notna().sum()} docentes com nota")

    linha = r.set_index("siape")
    componentes["observacao"] = [_observacoes(linha.loc[c["siape"]], c) for c in componentes.to_dict("records")]

    # ---------------- dimensões e chaves substitutas ----------------
    dim_u = dim_u.reset_index(drop=True)
    dim_u.insert(0, "sk_unidade", np.arange(1, len(dim_u) + 1))
    sk_u = dict(zip(dim_u["id_unidade"], dim_u["sk_unidade"]))

    xref = idt.tabela_xref(reg, cad)
    m = cad.mestre.copy()
    ids = xref.pivot_table(index="siape", columns="tipo_identificador", values="valor", aggfunc="first")
    dd = docentes.drop_duplicates("siape").copy()
    dd = dd[dd["siape"].isin(universo["siape"])]
    dd["id_servidor"] = dd["siape"].map(ids.get("ID_SERVIDOR", pd.Series(dtype=str)))
    dd["id_docente_sigaa"] = dd["siape"].map(ids.get("ID_DOCENTE_SIGAA", pd.Series(dtype=str)))
    dd["id_docente_mestre"] = dd["siape"].map(dict(zip(m["siape"], m["id_docente_mestre"])))
    dd["nome_exibicao"] = dd["nome"].map(nome_exibicao)
    dd["regime_trabalho"] = dd["tipo_jornada_trabalho"]
    dd["data_admissao"] = pd.to_datetime(dd["admissao"].str[:10], format="%Y/%m/%d", errors="coerce").dt.date
    dd["sk_unidade_lotacao"] = pd.to_numeric(dd["id_unidade_lotacao"]).astype(int).map(sk_u)
    dd["url_sigaa"] = "https://sigaa.ufrn.br/sigaa/public/docente/portal.jsf?siape=" + dd["siape"]
    cols_doc = ["id_docente_mestre", "siape", "id_servidor", "id_docente_sigaa", "nome", "nome_exibicao",
                "sexo", "formacao", "categoria", "classe_funcional", "vinculo", "regime_trabalho",
                "data_admissao", "sk_unidade_lotacao", "url_sigaa"]
    dim_doc = aplicar_scd2(dim_docente_anterior, dd[cols_doc], data_ref)
    dim_doc = dim_doc[["sk_docente"] + cols_doc + ["valido_de", "valido_ate", "registro_atual", "hash_atributos"]]
    sk_d = dict(zip(dim_doc.loc[dim_doc["registro_atual"].astype(bool), "siape"],
                    dim_doc.loc[dim_doc["registro_atual"].astype(bool), "sk_docente"]))

    sk_ciclo = periodos[-1]
    rotulo = f"Ranking {periodos[-1] // 10}.{periodos[-1] % 10}"
    ciclo = pd.DataFrame([dict(sk_ciclo=sk_ciclo, sk_metodologia=1, rotulo=rotulo,
                               periodo_inicial=periodos[0], periodo_final=periodos[-1],
                               dt_execucao=agora_iso(), commit_pipeline=None,
                               hash_insumos=json.dumps(ins.manifesto), publicado=True)])
    dim_periodo = pd.DataFrame([dict(sk_periodo=p, ano=p // 10, periodo=p % 10,
                                     ano_periodo=f"{p // 10}.{p % 10}") for p in periodos])

    def com_sk(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        out.insert(0, "sk_docente", out.pop("siape").map(sk_d))
        out.insert(0, "sk_ciclo", sk_ciclo)
        return out

    sk_ind = {i.codigo: i.sk for i in INDICADORES}
    sk_selo = {c: s for s, c, *_ in SELOS}
    r["sk_unidade"] = r["id_unidade_lotacao"].map(sk_u)
    r["sk_faixa"] = r["estrelas"]  # sk_faixa: 1=5★ ... 5=1★
    r["sk_faixa"] = r["sk_faixa"].map(lambda e: None if pd.isna(e) else 6 - int(e)).astype("Int64")
    cols_rank = ["siape", "sk_unidade", "sk_situacao", "sk_faixa", "n_ensino", "n_pesquisa",
                 "n_extensao", "n_digital", "peso_ef_ensino", "peso_ef_pesquisa", "peso_ef_extensao",
                 "peso_ef_digital", "score_base", "bonus_gestao", "score_final", "estrelas", "posicao_geral", "posicao_unidade",
                 "percentil_geral", "semestres_disponiveis", "qtd_turmas_avaliadas",
                 "qtd_discentes_total", "indice_confianca"]
    fato_rank = com_sk(r[cols_rank])

    fc = componentes.copy()
    fc["sk_indicador"] = fc["codigo"].map(sk_ind)
    fato_comp = com_sk(fc[["siape", "sk_indicador", "valor_bruto", "valor_tratado", "grupo_min",
                           "grupo_max", "valor_normalizado", "contribuicao_pontos", "observacao"]])
    est = stats.copy()
    est.insert(0, "sk_ciclo", sk_ciclo)
    est["sk_indicador"] = est.pop("codigo").map(sk_ind)
    est = est[["sk_ciclo", "id_grupo_normalizacao", "nivel_normalizacao", "sk_indicador", "qtd_docentes",
               "minimo", "maximo", "media", "p05", "p95"]]
    bridge = com_sk(sel.assign(sk_selo=sel["codigo"].map(sk_selo))[["siape", "sk_selo"]])

    f_aval = com_sk(f_aval)
    f_ic = com_sk(f_ic)
    carteira = com_sk(carteira)
    dim_acao.insert(0, "sk_acao", np.arange(1, len(dim_acao) + 1))
    dim_acao = dim_acao[["sk_acao", "id_atividade", "tipo_atividade", "titulo", "area_tematica",
                         "situacao", "flag_acao_integrada", "data_inicio", "data_fim"]]
    f_ext["sk_acao"] = f_ext["id_atividade"].map(dict(zip(dim_acao["id_atividade"], dim_acao["sk_acao"])))
    f_ext = com_sk(f_ext[["siape", "sk_acao", "papel", "ano", "qtd_discentes", "publico_externo",
                          "metodo_vinculo", "confianca_vinculo"]])
    fontes_sk = {"SIGAA": 1, "LATTES": 2, "GITHUB": 3, "YOUTUBE": 4, "SITE": 5}
    if not f_dig.empty:
        f_dig["sk_fonte"] = f_dig.pop("fonte").map(fontes_sk)
        f_dig = com_sk(f_dig[["siape", "sk_fonte", "dt_coleta", "perfil_encontrado", "url_perfil",
                              "dt_ultima_atualizacao", "metrica_valor", "metrica_nome"]])
    else:
        f_dig = pd.DataFrame(columns=["sk_ciclo", "sk_docente", "sk_fonte", "dt_coleta", "perfil_encontrado",
                                      "url_perfil", "dt_ultima_atualizacao", "metrica_valor", "metrica_nome"])

    pend = pd.DataFrame(reg.pendentes, columns=[
        "dataset_origem", "chave_registro", "nome_informado", "id_informado", "id_unidade_informada",
        "motivo", "candidatos", "status_revisao"]).drop_duplicates(["dataset_origem", "chave_registro", "motivo"])
    pend.insert(0, "id_pendente", np.arange(1, len(pend) + 1))
    pend["dt_registro"] = agora_iso()
    descartados = cur.carregar_descartes(descartes)
    if descartados:  # decisão humana "não é docente do quadro": sai da fila, fica registrada
        chave = list(zip(pend["dataset_origem"].map(cur.tipo_da_pendencia), pend["chave_registro"].astype(str)))
        pend.loc[[c in descartados for c in chave], "status_revisao"] = "DESCARTADO"
    xref.insert(0, "id_xref", np.arange(1, len(xref) + 1))
    xref["dt_vinculo"] = agora_iso()
    xref = xref.drop(columns="siape")
    mestre = m[["id_docente_mestre", "siape", "nome", "nome_normalizado", "chave_fonetica",
                "flag_homonimo", "origem_cadastro"]].assign(dt_carga=agora_iso())
    dim_u_out = dim_u[["sk_unidade", "id_unidade", "nome_unidade", "sigla", "tipo_academica", "id_centro",
                       "nome_centro", "sigla_centro", "municipio", "hierarquia",
                       "id_grupo_normalizacao", "nivel_normalizacao"]]
    sem_centro = universo["id_centro"].isna().sum()
    if sem_centro:
        log(f"Aviso: {sem_centro} docentes sem centro identificado")
    usados = set(universo["id_unidade_lotacao"]) | set(universo["id_centro"].dropna().astype(int))
    dim_u_out = dim_u_out[dim_u_out["id_unidade"].isin(usados)]

    tabelas = {
        "core.docente_mestre": mestre, "core.xref_identificador": xref, "core.vinculo_pendente": pend,
        "dw.dim_periodo_letivo": dim_periodo, "dw.dim_unidade": dim_u_out, "dw.dim_docente": dim_doc,
        "dw.dim_situacao_funcional": construir_dim_situacao(), "dw.dim_ciclo_apuracao": ciclo,
        "dw.dim_acao_extensao": dim_acao,
        "dw.fato_avaliacao_turma": f_aval, "dw.fato_carteira_pesquisa": carteira,
        "dw.fato_orientacao_ic": f_ic, "dw.fato_participacao_extensao": f_ext,
        "dw.fato_presenca_digital": f_dig, "dw.fato_ranking_docente": fato_rank,
        "dw.fato_score_componente": fato_comp, "dw.fato_estatistica_grupo": est,
        "dw.bridge_ranking_selo": bridge,
    }
    tabelas.update({f"dw.{k}": v for k, v in tabelas_metodologia(met).items()})

    # ---------------- qualidade ----------------
    elig = r[r["flag_elegivel_ranking"]]
    qualidade = {
        "universo": {"docentes_cadastro": len(docentes), "docentes_quadro": len(universo),
                     "elegiveis": int(r["flag_elegivel_ranking"].sum()),
                     "com_nota": int(elig["score_final"].notna().sum()),
                     "flags": {f: int(r[f].sum()) for f in FLAGS},
                     "grupos_normalizacao": universo["grupo_nivel"].value_counts().to_dict()},
        "vinculo": {"xref_por_metodo": xref.groupby(["tipo_identificador", "metodo_vinculo"]).size()
                    .rename("n").reset_index().to_dict("records"),
                    "pendencias_por_motivo": pend.groupby(["dataset_origem", "motivo"]).size()
                    .rename("n").reset_index().to_dict("records")},
        "ensino": q_ens, "pesquisa": q_pesq, "extensao": q_ext, "digital": q_dig,
        "distribuicao": {"estrelas": elig["estrelas"].value_counts().sort_index().to_dict(),
                         "score_quartis": elig["score_final"].quantile([0, .25, .5, .75, 1]).round(2).to_dict(),
                         "dimensoes_media": {d: round(float(elig[f"n_{d.lower()}"].mean()), 2)
                                             for d in DIMENSOES}},
    }
    metadados = {
        "ciclo": rotulo, "sk_ciclo": sk_ciclo, "periodos": [f"{p // 10}.{p % 10}" for p in periodos],
        "janela": {"inicio": ini_j.date().isoformat(), "fim": fim_j.date().isoformat()},
        "gerado_em": agora_iso(), "fonte": ins.fonte,
        "metodologia": {"versao": met.versao, "pesos": met.pesos, "k_prior": met.k_prior,
                        "taxa_resposta_referencia": met.taxa_resposta_referencia,
                        "bonus_gestao": met.bonus_gestao,
                        "min_docentes_grupo": met.min_docentes_grupo,
                        "winsor": [met.winsor_inferior, met.winsor_superior]},
        "faixas": tabelas["dw.dim_faixa_classificacao"].to_dict("records"),
        "indicadores": tabelas["dw.dim_indicador"].to_dict("records"),
        "selos": tabelas["dw.dim_selo"].to_dict("records"),
        "qualidade": qualidade,
    }

    escrever_tabelas(tabelas, destino / "tabelas")
    doc_publico = json_publico(r, componentes, sel, metadados)
    escrever_json(doc_publico, destino / "ranking_publico.json")
    escrever_json_web(doc_publico, destino)
    # Disciplinas lecionadas (só para os relatos de aprovação dos estudantes; não entram no score)
    disc = dsc.disciplinas_por_docente(turmas, dsc.ler_componentes(ins.arquivos.get("componentes")), set(universo["siape"]))
    escrever_json(disc, destino / "disciplinas.json")
    log(f"Disciplinas: {sum(len(v) for v in disc.values())} pares docente-disciplina de {len(disc)} docentes")
    (destino / "relatorio_qualidade.json").write_text(
        json.dumps(_limpar_json(qualidade), ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    if gerar_revisao:
        evid = (pd.read_csv(evidencias_sigaa, sep=";", dtype=str)
                if evidencias_sigaa and Path(evidencias_sigaa).exists() else None)
        rev = cur.montar_revisao(pend, universo, dim_u, avaliacoes, turmas, atividades, bolsistas, grupos,
                                 pesquisadores, ini_j, fim_j, evidencias=evid)
        alvo = cur.destino_seguro(destino / "revisao_pendencias.xlsx")
        if alvo.name != "revisao_pendencias.xlsx":
            log("Aviso: a planilha anterior está aberta ou tem decisões não importadas; ela foi preservada.")
        cur.escrever_planilha(rev, universo, dim_u, alvo, rotulo)
        log(f"Planilha de revisão: {len(rev)} decisões pendentes em {alvo}")
    log(f"Base curada escrita em {destino}")
    return {"tabelas": tabelas, "ranking": r, "componentes": componentes, "qualidade": qualidade}


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fonte", choices=["real", "simulada"], default="simulada")
    ap.add_argument("--periodo-final", type=int, help="ex.: 20252 (padrão: último disponível)")
    ap.add_argument("--dados", type=Path, default=RAIZ / "data")
    ap.add_argument("--atualizar", action="store_true", help="rebaixa os CSVs mesmo com cache")
    ap.add_argument("--coletar-digital", action="store_true",
                    help="coleta perfis no SIGAA (1 req/s); sem isso usa só o cache existente")
    ap.add_argument("--manuais", type=Path, default=RAIZ / "etl" / "curadoria" / "vinculos_manuais.csv")
    ap.add_argument("--descartes", type=Path, default=RAIZ / "etl" / "curadoria" / "descartes.csv")
    ap.add_argument("--confirmados-sigaa", type=Path, default=RAIZ / "etl" / "curadoria" / "vinculos_sigaa.csv")
    ap.add_argument("--evidencias-sigaa", type=Path, default=RAIZ / "etl" / "curadoria" / "evidencias_sigaa.csv")
    a = ap.parse_args(argv)

    if a.fonte == "simulada":
        from .simulador import gerar
        ins, periodos, perfis = gerar(a.dados / "raw" / "simulado")
    else:
        log("Baixando/verificando insumos do dados.ufrn.br ...")
        ins, periodos = baixar_insumos(a.dados / "raw" / "real", METODOLOGIA.janela_anos,
                                       a.periodo_final, a.atualizar, log=log)
        cache_dig = a.dados / "raw" / "real" / "sigaa_perfis"
        if a.coletar_digital:
            universo = definir_universo(ler_csv(ins.um("docentes")))
            perfis = dig.coletar(list(universo["siape"]), cache_dig, log=log)
        else:
            perfis = dig.ler_cache(cache_dig)
            log(f"Perfis digitais em cache: {len(perfis)}")

    destino = a.dados / "curated" / a.fonte / f"ciclo_{periodos[-1]}"
    anteriores = sorted(p for p in (a.dados / "curated" / a.fonte).glob("ciclo_*")
                        if p != destino and (p / "tabelas" / "dw.dim_docente.csv").exists())
    ant = pd.read_csv(anteriores[-1] / "tabelas" / "dw.dim_docente.csv", dtype=str) if anteriores else None
    if ant is not None:
        ant["sk_docente"] = ant["sk_docente"].astype(int)
    executar(ins, periodos, destino, perfis, manuais=a.manuais, dim_docente_anterior=ant,
             descartes=a.descartes, confirmados_sigaa=a.confirmados_sigaa, evidencias_sigaa=a.evidencias_sigaa)
    return 0


if __name__ == "__main__":
    sys.exit(main())
