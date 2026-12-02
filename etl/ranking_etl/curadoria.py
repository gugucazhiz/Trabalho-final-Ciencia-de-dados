"""Curadoria humana dos vínculos que a máquina não resolveu com segurança.

Fluxo:
  1. O pipeline gera <ciclo>/revisao_pendencias.xlsx (montar_revisao + escrever_planilha).
  2. Uma pessoa escolhe, em cada linha, o candidato certo (ou "Outro SIAPE",
     "Não é docente do quadro", "Não sei").
  3. `python -m ranking_etl.curadoria importar <planilha.xlsx>` grava as decisões em
     curadoria/vinculos_manuais.csv e curadoria/descartes.csv.
  4. Na próxima execução, os vínculos manuais têm precedência sobre todas as regras,
     e as pendências descartadas saem da fila.
O importador recalcula tudo a partir das escolhas: não depende de o Excel ter
calculado as fórmulas da planilha.
"""
from __future__ import annotations

import argparse
import difflib
import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import pandas as pd

from .config import EXTENSAO_PESO_TIPO
from .limpeza import normalizar_nome, normalizar_texto, para_data

# pendência (dataset) -> tipo de identificador usado na decisão manual
TIPO_POR_DATASET = {
    "avaliacoes-de-docencia": "ID_DOCENTE_SIGAA",
    "atividades-de-extensao": "ACAO_EXTENSAO",
}
TIPO_PADRAO = "ID_SERVIDOR"  # pesquisadores, bolsistas de IC, grupos, id_servidor
MOTIVOS_REVISAVEIS = {"SEM_CANDIDATO", "HOMONIMO", "MULTIPLOS_CANDIDATOS",
                      "FUZZY_BAIXA_CONFIANCA", "CONFLITO_PONTE"}
DECISOES = ["Candidato 1", "Candidato 2", "Candidato 3", "Outro SIAPE",
            "Não é docente do quadro", "Não sei"]
_PARTICULAS = {"DE", "DA", "DO", "DAS", "DOS", "E"}
MOTIVO_LEGIVEL = {
    "SEM_CANDIDATO": "Nome não bate com nenhum docente",
    "HOMONIMO": "Homônimo: mais de uma pessoa com o mesmo nome",
    "MULTIPLOS_CANDIDATOS": "Mais de um candidato possível",
    "FUZZY_BAIXA_CONFIANCA": "Nome parecido, mas não idêntico",
    "CONFLITO_PONTE": "Identificador aponta para pessoas diferentes",
}
DATASET_LEGIVEL = {
    "avaliacoes-de-docencia": "Avaliação discente",
    "atividades-de-extensao": "Extensão",
    "bolsistas-de-iniciacao-cientifica": "Iniciação Científica",
    "pesquisadores": "Projetos de pesquisa",
    "grupos-de-pesquisa": "Grupos de pesquisa",
    "projetos-de-ensino": "Projetos de ensino",
    "id_servidor": "Pesquisa (vários)",
}


def tipo_da_pendencia(dataset: str) -> str:
    return TIPO_POR_DATASET.get(dataset, TIPO_PADRAO)


def _plural(n: int, sing: str, plur: str) -> str:
    return f"{n} {sing if n == 1 else plur}"


# ---------------------------------------------------------------------------
# Candidatos
# ---------------------------------------------------------------------------
class Buscador:
    """Busca docentes do universo parecidos com um nome (blocking por 1º e último token)."""

    def __init__(self, universo: pd.DataFrame, nome_unidade: dict, sigla_centro: dict):
        self.u = universo.set_index("siape")
        self.nomes = {s: normalizar_nome(n) for s, n in self.u["nome"].items()}
        self.por_token: dict[str, set] = defaultdict(set)
        for s, n in self.nomes.items():
            toks = [t for t in str(n).split() if t not in _PARTICULAS]
            if toks:
                self.por_token["P:" + toks[0]].add(s)
                self.por_token["U:" + toks[-1]].add(s)
        self.nome_unidade = nome_unidade
        self.sigla_centro = sigla_centro

    def descrever(self, siape: str, similaridade: float | None, extra: str = "") -> str:
        r = self.u.loc[siape]
        unidade = self.nome_unidade.get(int(r["id_unidade_lotacao"]), r.get("lotacao", ""))
        centro = self.sigla_centro.get(int(r["id_unidade_lotacao"])) or ""
        partes = [str(r["nome"]), f"SIAPE {siape}", f"{unidade}{f' ({centro})' if centro else ''}"]
        if similaridade is not None:
            partes.append(f"nome {similaridade:.0%} igual")
        if extra:
            partes.append(extra)
        return " · ".join(partes)

    def similaridade(self, nome: str, siape: str) -> float:
        return difflib.SequenceMatcher(None, normalizar_nome(nome) or "", self.nomes.get(siape) or "").ratio()

    def parecidos(self, nome: str, id_centro=None, n: int = 3) -> list[tuple[str, float]]:
        alvo = normalizar_nome(nome)
        if not isinstance(alvo, str):
            return []
        toks = [t for t in alvo.split() if t not in _PARTICULAS]
        bloco = set()
        if toks:
            bloco |= self.por_token.get("P:" + toks[0], set()) | self.por_token.get("U:" + toks[-1], set())
        pontuados = []
        for s in bloco:
            sim = difflib.SequenceMatcher(None, alvo, self.nomes[s]).ratio()
            if sim >= 0.6:
                centro_s = self.u.at[s, "id_centro"]
                mesmo = not pd.isna(id_centro) and not pd.isna(centro_s) and int(centro_s) == int(id_centro)
                bonus = 0.02 if mesmo else 0
                pontuados.append((s, sim, sim + bonus))
        pontuados.sort(key=lambda x: -x[2])
        return [(s, sim) for s, sim, _ in pontuados[:n]]


# ---------------------------------------------------------------------------
# Linhas da revisão
# ---------------------------------------------------------------------------
def montar_revisao(pend: pd.DataFrame, universo: pd.DataFrame, dim_u: pd.DataFrame,
                   avaliacoes: pd.DataFrame, turmas: pd.DataFrame, extensao: pd.DataFrame,
                   bolsistas: pd.DataFrame, grupos: pd.DataFrame, pesquisadores: pd.DataFrame,
                   ini_janela: pd.Timestamp, fim_janela: pd.Timestamp,
                   evidencias: pd.DataFrame | None = None) -> pd.DataFrame:
    """Uma linha por decisão a tomar, com até 3 candidatos e a prioridade.

    evidencias (curadoria/evidencias_sigaa.csv): candidatos CONTRADITOS pelo SIGAA são
    removidos; os demais ganham a evidência na descrição.
    """
    resultado_sigaa: dict[tuple[str, str, str], tuple[str, str]] = {}
    if evidencias is not None and not evidencias.empty:
        for e in evidencias.itertuples():
            resultado_sigaa[(e.tipo_identificador, str(e.valores), str(e.siape))] = (e.resultado, e.evidencia)
    p = pend[pend["motivo"].isin(MOTIVOS_REVISAVEIS) & (pend["status_revisao"] == "ABERTO")].copy()
    nome_unidade = dict(zip(dim_u["id_unidade"].astype(int), dim_u["nome_unidade"]))
    sigla_centro = dict(zip(dim_u["id_unidade"].astype(int), dim_u["sigla_centro"]))
    centro_de = dict(zip(dim_u["id_unidade"].astype(int), dim_u["id_centro"]))
    busca = Buscador(universo, nome_unidade, sigla_centro)
    no_universo = set(universo["siape"])

    # contexto para "o que está em jogo"
    turmas_por_doc = avaliacoes.groupby("id_docente")["id_turma"].nunique()
    tu = turmas[["id_turma", "siape"]].dropna().drop_duplicates()
    av_tu = avaliacoes[["id_docente", "id_turma"]].drop_duplicates().merge(tu, on="id_turma")
    turmas_em_comum = av_tu.groupby(["id_docente", "siape"]).size()
    bo = bolsistas.copy()
    bo["ini"] = para_data(bo["inicio"])
    bo = bo[(bo["ini"] >= ini_janela) & (bo["ini"] <= fim_janela)]
    ic_por_serv = bo.drop_duplicates(["id_orientador", "id_discente", "cota"]).groupby("id_orientador").size()
    grupos_por_serv = grupos.groupby("id_coordenador")["id_grupo_pesquisa"].nunique()
    pq = pesquisadores.set_index("id_servidor")
    tipo_acao = dict(zip(extensao["id_atividade"], extensao["tipo_atividade"].map(normalizar_texto)))

    linhas = []

    def candidatos_de(json_cand) -> list[str]:
        if not isinstance(json_cand, str):
            return []
        return [c["siape"] for c in json.loads(json_cand) if c.get("siape")]

    # --- extensão: uma decisão por (nome, unidade) -------------------------------
    ext = p[p["dataset_origem"] == "atividades-de-extensao"].copy()
    ext["_nome"] = ext["nome_informado"].map(normalizar_nome)
    for (nome_n, uid), g in ext.groupby(["_nome", ext["id_unidade_informada"].fillna(-1)], dropna=False):
        ids = sorted(g["chave_registro"].astype(str))
        programas = sum(tipo_acao.get(i) == "PROGRAMA" for i in ids)
        pontos = sum(EXTENSAO_PESO_TIPO.get(tipo_acao.get(i), 1) for i in ids)
        uid = None if uid == -1 else int(uid)
        cands = [s for s in candidatos_de(g["candidatos"].iloc[0]) if s in no_universo]
        fora = [s for s in candidatos_de(g["candidatos"].iloc[0]) if s not in no_universo]
        achados = [(s, busca.similaridade(g["nome_informado"].iloc[0], s)) for s in cands]
        if not achados:
            achados = busca.parecidos(g["nome_informado"].iloc[0], centro_de.get(uid) if uid else None)
        em_jogo = _plural(len(ids), "ação de extensão", "ações de extensão")
        if programas:
            em_jogo += f" ({_plural(programas, 'programa', 'programas')})"
        linhas.append(dict(
            dataset="atividades-de-extensao", motivo=g["motivo"].iloc[0],
            nome=g["nome_informado"].iloc[0], unidade=nome_unidade.get(uid, "") if uid else "",
            em_jogo=em_jogo, peso=pontos * 2, achados=achados,
            obs=f"Há homônimo fora do quadro: SIAPE {', '.join(fora)}" if fora else "",
            tipo="ACAO_EXTENSAO", valores=",".join(ids)))

    # --- avaliações: candidatos pelo nome; colegas de turma com nome diferente NÃO ---
    for r in p[p["dataset_origem"] == "avaliacoes-de-docencia"].itertuples():
        idd = str(r.chave_registro)
        comuns = turmas_em_comum.get(idd)
        achados, extras = {}, {}
        if comuns is not None:
            for s, k in comuns.items():
                sim = busca.similaridade(r.nome_informado, s)
                if s in no_universo and sim >= 0.6:  # quem só dividia a turma não é candidato
                    achados[s] = sim
                    extras[s] = _plural(int(k), "turma em comum", "turmas em comum")
        for s, sim in busca.parecidos(r.nome_informado):
            achados.setdefault(s, sim)
        achados = sorted(achados.items(), key=lambda x: -x[1])[:3]
        n = int(turmas_por_doc.get(idd, 0))
        obs = "" if achados else ("Nenhum docente do quadro com nome parecido: provavelmente ex-substituto, "
                                  "aposentado ou docente externo.")
        linhas.append(dict(
            dataset="avaliacoes-de-docencia", motivo=r.motivo, nome=r.nome_informado, unidade="",
            em_jogo=_plural(n, "turma avaliada", "turmas avaliadas"), peso=n, achados=achados,
            extras=extras, obs=obs, tipo="ID_DOCENTE_SIGAA", valores=idd))

    # --- id_servidor (IC, grupos, pesquisadores) ----------------------------------
    resto = p[~p["dataset_origem"].isin(["atividades-de-extensao", "avaliacoes-de-docencia"])]
    for ids_serv, g in resto.groupby("chave_registro"):
        r = g.iloc[0]
        ids_serv = str(ids_serv)
        ic = int(ic_por_serv.get(ids_serv, 0))
        gr = int(grupos_por_serv.get(ids_serv, 0))
        proj = 0
        if ids_serv in pq.index:
            linha_pq = pq.loc[ids_serv]
            linha_pq = linha_pq.iloc[0] if isinstance(linha_pq, pd.DataFrame) else linha_pq
            proj = int(pd.to_numeric(linha_pq[["coordenador", "internos", "externos"]], errors="coerce").fillna(0).sum())
        partes = []
        if ic:
            partes.append(_plural(ic, "orientação de IC", "orientações de IC"))
        if gr:
            partes.append(f"coordena {_plural(gr, 'grupo', 'grupos')} de pesquisa")
        if proj:
            partes.append(_plural(proj, "projeto de pesquisa", "projetos de pesquisa"))
        uid = None if pd.isna(r["id_unidade_informada"]) else int(r["id_unidade_informada"])
        cands = [s for s in candidatos_de(r["candidatos"]) if s in no_universo]
        fora = [s for s in candidatos_de(r["candidatos"]) if s not in no_universo]
        achados = [(s, busca.similaridade(r["nome_informado"], s)) for s in cands] or \
            busca.parecidos(r["nome_informado"], centro_de.get(uid) if uid else None)
        linhas.append(dict(
            dataset=r["dataset_origem"], motivo=r["motivo"], nome=r["nome_informado"],
            unidade=nome_unidade.get(uid, "") if uid else "",
            em_jogo="; ".join(partes) or "sem registros na janela", peso=2 * ic + 3 * gr + proj,
            achados=achados, obs=f"Há homônimo fora do quadro: SIAPE {', '.join(fora)}" if fora else "",
            tipo="ID_SERVIDOR", valores=ids_serv))

    saida = []
    for l in linhas:
        achados, extras = [], dict(l.get("extras", {}))
        for s, sim in l["achados"]:
            res, ev = resultado_sigaa.get((l["tipo"], str(l["valores"]), s), (None, None))
            if res == "CONTRADITO":
                continue  # a página pública do candidato não tem nenhum dos registros
            if res in ("CONFIRMADO", "INCONCLUSIVO") and ev:
                extras[s] = "; ".join(x for x in (extras.get(s), f"SIGAA: {ev}") if x)
            achados.append((s, sim))
        if l["achados"] and not achados:
            l["obs"] = "; ".join(x for x in (l["obs"], "Os candidatos por nome foram descartados: a página pública "
                                             "deles no SIGAA não tem nenhum destes registros.") if x)
        achados = achados[:3]
        l["extras"] = extras
        melhor = max((s for _, s in achados), default=0.0)
        if melhor >= 0.85 and l["peso"] >= 2:
            prioridade = "1 - Alta"
        elif melhor >= 0.70 or l["peso"] >= 5:
            prioridade = "2 - Média"
        else:
            prioridade = "3 - Baixa"
        extras = l.get("extras", {})
        linha = dict(prioridade=prioridade, dataset=DATASET_LEGIVEL.get(l["dataset"], l["dataset"]),
                     motivo=MOTIVO_LEGIVEL.get(l["motivo"], l["motivo"]), em_jogo=l["em_jogo"],
                     nome=l["nome"] or "", unidade=l["unidade"] or "", obs=l["obs"],
                     tipo=l["tipo"], valores=l["valores"], peso=l["peso"], melhor=melhor)
        for i in range(3):
            if i < len(achados):
                s, sim = achados[i]
                linha[f"cand{i + 1}"] = busca.descrever(s, sim, extras.get(s, ""))
                linha[f"cand{i + 1}_siape"] = s
            else:
                linha[f"cand{i + 1}"] = ""
                linha[f"cand{i + 1}_siape"] = ""
        saida.append(linha)
    df = pd.DataFrame(saida)
    if df.empty:
        return df
    return df.sort_values(["prioridade", "peso", "melhor"], ascending=[True, False, False]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Planilha
# ---------------------------------------------------------------------------
def escrever_planilha(rev: pd.DataFrame, universo: pd.DataFrame, dim_u: pd.DataFrame,
                      caminho: Path, rotulo_ciclo: str) -> None:
    from openpyxl import Workbook
    from openpyxl.comments import Comment
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    F = "Arial"
    fonte = Font(name=F, size=10)
    negrito = Font(name=F, size=10, bold=True)
    cab_font = Font(name=F, size=10, bold=True, color="FFFFFF")
    cab_fill = PatternFill("solid", fgColor="404040")
    entrada = PatternFill("solid", fgColor="FFF2CC")   # células para preencher
    calc = PatternFill("solid", fgColor="EDEDED")      # fórmulas: não editar
    fina = Side(style="thin", color="BFBFBF")
    borda = Border(left=fina, right=fina, top=fina, bottom=fina)
    quebra = Alignment(wrap_text=True, vertical="top")

    wb = Workbook()
    # ------------------------------------------------------------------ Leia-me
    leia = wb.active
    leia.title = "Leia-me"
    textos = [
        ("Revisão de vínculos pendentes — " + rotulo_ciclo, Font(name=F, size=14, bold=True)),
        ("", fonte),
        ("Cada linha da aba Revisao é um registro (avaliação, ação de extensão, orientação de IC, projeto) que o pipeline "
         "não conseguiu ligar com segurança a um docente. Enquanto ninguém decidir, esse registro não soma pontos.", fonte),
        ("", fonte),
        ("COMO PREENCHER (só as colunas amarelas, K a N):", negrito),
        ("1. Leia 'Nome informado', 'Unidade informada' e os candidatos (H, I, J). Cada candidato traz nome, SIAPE, "
         "lotação e o quanto o nome se parece com o informado.", fonte),
        ("2. Em 'Decisão' (K), escolha na lista: Candidato 1, 2 ou 3; 'Outro SIAPE' (e digite o SIAPE em L); "
         "'Não é docente do quadro' (técnico, aposentado, externo); ou 'Não sei'.", fonte),
        ("3. Justifique em M (ex.: 'mesmo Lattes', 'confirmado com o departamento') e assine em N.", fonte),
        ("4. Confira as colunas cinza (O a Q): elas mostram o SIAPE escolhido, o nome dele no cadastro e o status. "
         "Status 'SIAPE inválido' ou 'Falta SIAPE' indica erro de preenchimento.", fonte),
        ("5. Salve e rode: python -m ranking_etl.curadoria importar <esta planilha>", fonte),
        ("", fonte),
        ("REGRA DE OURO: atribuir produção à pessoa errada é pior do que não atribuir. Na dúvida, escolha 'Não sei'.", negrito),
        ("", fonte),
        ("PRIORIDADE: 1 - Alta = nome muito parecido (>= 85%) e vários registros em jogo; 2 - Média = nome razoavelmente "
         "parecido ou muitos registros; 3 - Baixa = o resto. Comece pelas altas.", fonte),
        ("Uma linha de Extensão vale para todas as ações daquele coordenador naquela unidade.", fonte),
        ("", fonte),
        ("EXEMPLO DE LINHA PREENCHIDA (não é importado):", negrito),
    ]
    for i, (t, f) in enumerate(textos, 1):
        c = leia.cell(row=i, column=1, value=t)
        c.font = f
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ex_ini = len(textos) + 1
    ex_cab = ["Nome informado", "Candidato 1", "Decisão", "SIAPE (se Outro)", "Justificativa", "Revisado por"]
    ex_val = ["RAIMUNDO NONATO BEZERA JUNIOR",
              "Raimundo Nonato Bezerra Junior · SIAPE 1100058 · Departamento de Bioquímica (CCS) · nome 98% igual",
              "Candidato 1", "", "Erro de digitação no sobrenome; mesma unidade", "Maria (DPI)"]
    for j, (h, v) in enumerate(zip(ex_cab, ex_val), 1):
        hc = leia.cell(row=ex_ini, column=j, value=h)
        hc.font, hc.fill, hc.border = cab_font, cab_fill, borda
        vc = leia.cell(row=ex_ini + 1, column=j, value=v)
        vc.font, vc.border, vc.alignment = fonte, borda, quebra
        if j >= 3:
            vc.fill = entrada
    leia.column_dimensions["A"].width = 110
    for col, w in zip("BCDEF", [60, 16, 16, 36, 16]):
        leia.column_dimensions[col].width = w
    leia.cell(row=ex_ini + 3, column=1, value="LEGENDA DE CORES:").font = negrito
    leg = [(entrada, "Amarelo: preencher"), (calc, "Cinza: calculado, não editar")]
    for k, (fill, t) in enumerate(leg):
        c = leia.cell(row=ex_ini + 4 + k, column=1, value=t)
        c.fill, c.font = fill, fonte

    # ------------------------------------------------------------------ Docentes
    doc = wb.create_sheet("Docentes")
    nome_unidade = dict(zip(dim_u["id_unidade"].astype(int), dim_u["nome_unidade"]))
    sigla_centro = dict(zip(dim_u["id_unidade"].astype(int), dim_u["sigla_centro"]))
    cab = ["SIAPE", "Nome", "Lotação", "Centro"]
    for j, h in enumerate(cab, 1):
        c = doc.cell(row=1, column=j, value=h)
        c.font, c.fill = cab_font, cab_fill
    u = universo.sort_values("nome")
    for i, r in enumerate(u.itertuples(), 2):
        uid = int(r.id_unidade_lotacao)
        vals = [str(r.siape), r.nome, nome_unidade.get(uid, r.lotacao), sigla_centro.get(uid) or ""]
        for j, v in enumerate(vals, 1):
            c = doc.cell(row=i, column=j, value=v)
            c.font = fonte
            if j == 1:
                c.number_format = "@"
    n_doc = len(u) + 1
    for col, w in zip("ABCD", [12, 45, 55, 14]):
        doc.column_dimensions[col].width = w
    doc.freeze_panes = "A2"
    doc.auto_filter.ref = f"A1:D{n_doc}"

    # ------------------------------------------------------------------ Revisao
    ws = wb.create_sheet("Revisao", 1)
    colunas = [
        ("Nº", 6), ("Prioridade", 11), ("Fonte", 18), ("Motivo", 24), ("O que está em jogo", 26),
        ("Nome informado", 30), ("Unidade informada", 28), ("Candidato 1", 48), ("Candidato 2", 48),
        ("Candidato 3", 48), ("Decisão", 22), ("SIAPE (se Outro)", 14), ("Justificativa", 32),
        ("Revisado por", 14), ("SIAPE escolhido", 13), ("Nome no cadastro", 32), ("Status", 14),
        ("tipo_chave", 10), ("valores_chave", 10), ("cand1_siape", 10), ("cand2_siape", 10),
        ("cand3_siape", 10), ("Observação", 34),
    ]
    for j, (h, w) in enumerate(colunas, 1):
        c = ws.cell(row=1, column=j, value=h)
        c.font, c.fill, c.border = cab_font, cab_fill, borda
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.cell(row=1, column=11).comment = Comment("Escolha na lista. Na dúvida, 'Não sei'.", "pipeline")
    ws.cell(row=1, column=12).comment = Comment("Só quando a Decisão for 'Outro SIAPE'. Consulte a aba Docentes.", "pipeline")
    ws.cell(row=1, column=17).comment = Comment(
        "Pendente = sem decisão ou 'Não sei'; Vincular = será importado; Descartar = não é docente; "
        "Falta SIAPE / SIAPE inválido = corrigir.", "pipeline")

    ref_a = f"Docentes!$A$2:$A${n_doc}"
    ref_b = f"Docentes!$B$2:$B${n_doc}"
    for i, r in enumerate(rev.itertuples(), 2):
        valores = [i - 1, r.prioridade, r.dataset, r.motivo, r.em_jogo, r.nome, r.unidade,
                   r.cand1, r.cand2, r.cand3, None, None, None, None]
        for j, v in enumerate(valores, 1):
            c = ws.cell(row=i, column=j, value=v)
            c.font, c.border, c.alignment = fonte, borda, quebra
            if 11 <= j <= 14:
                c.fill = entrada
        ws.cell(row=i, column=12).number_format = "@"
        formulas = [
            (15, f'=IF(K{i}="Candidato 1",T{i},IF(K{i}="Candidato 2",U{i},IF(K{i}="Candidato 3",V{i},'
                 f'IF(K{i}="Outro SIAPE",TRIM(L{i}&""),""))))'),
            (16, f'=IF(O{i}="","",IFERROR(INDEX({ref_b},MATCH(O{i},{ref_a},0)),"SIAPE não encontrado"))'),
            (17, f'=IF(OR(K{i}="",K{i}="Não sei"),"Pendente",IF(K{i}="Não é docente do quadro","Descartar",'
                 f'IF(O{i}="","Falta SIAPE",IF(P{i}="SIAPE não encontrado","SIAPE inválido","Vincular"))))'),
        ]
        for j, f in formulas:
            c = ws.cell(row=i, column=j, value=f)
            c.font, c.fill, c.border, c.alignment = fonte, calc, borda, quebra
        tecnicos = [r.tipo, r.valores, r.cand1_siape, r.cand2_siape, r.cand3_siape, r.obs]
        for j, v in enumerate(tecnicos, 18):
            c = ws.cell(row=i, column=j, value=v)
            c.font, c.border, c.alignment = fonte, borda, quebra
            c.number_format = "@"
    ultima = max(len(rev) + 1, 2)
    for col in ["R", "S", "T", "U", "V"]:
        ws.column_dimensions[col].hidden = True
    dv = DataValidation(type="list", formula1='"' + ",".join(DECISOES) + '"', allow_blank=True,
                        showErrorMessage=True, errorTitle="Decisão inválida",
                        error="Escolha uma opção da lista.")
    ws.add_data_validation(dv)
    dv.add(f"K2:K{ultima}")
    verde, cinza, verm = (PatternFill("solid", fgColor=c) for c in ("C6EFCE", "D9D9D9", "FFC7CE"))
    ws.conditional_formatting.add(f"Q2:Q{ultima}", FormulaRule(formula=[f'$Q2="Vincular"'], fill=verde))
    ws.conditional_formatting.add(f"Q2:Q{ultima}", FormulaRule(formula=[f'$Q2="Descartar"'], fill=cinza))
    ws.conditional_formatting.add(
        f"Q2:Q{ultima}", FormulaRule(formula=[f'OR($Q2="Falta SIAPE",$Q2="SIAPE inválido")'], fill=verm))
    ws.freeze_panes = "G2"
    ws.auto_filter.ref = f"A1:Q{ultima}"
    ws.row_dimensions[1].height = 30

    # ------------------------------------------------------------------ Resumo
    res = wb.create_sheet("Resumo", 2)
    cab = ["Fonte", "Linhas", "Vincular", "Descartar", "Pendente", "Com erro", "% decidido"]
    for j, h in enumerate(cab, 1):
        c = res.cell(row=1, column=j, value=h)
        c.font, c.fill, c.border = cab_font, cab_fill, borda
    fontes = sorted(rev["dataset"].unique()) if not rev.empty else []
    rc, rq = f"Revisao!$C$2:$C${ultima}", f"Revisao!$Q$2:$Q${ultima}"
    for i, fte in enumerate(fontes, 2):
        vals = [fte, f"=COUNTIF({rc},A{i})", f'=COUNTIFS({rc},A{i},{rq},"Vincular")',
                f'=COUNTIFS({rc},A{i},{rq},"Descartar")', f'=COUNTIFS({rc},A{i},{rq},"Pendente")',
                f'=COUNTIFS({rc},A{i},{rq},"Falta SIAPE")+COUNTIFS({rc},A{i},{rq},"SIAPE inválido")',
                f"=IF(B{i}=0,0,(C{i}+D{i})/B{i})"]
        for j, v in enumerate(vals, 1):
            c = res.cell(row=i, column=j, value=v)
            c.font, c.border = fonte, borda
        res.cell(row=i, column=7).number_format = "0.0%"
    tot = len(fontes) + 2
    res.cell(row=tot, column=1, value="Total").font = negrito
    for j, col in enumerate("BCDEF", 2):
        c = res.cell(row=tot, column=j, value=f"=SUM({col}2:{col}{tot - 1})")
        c.font, c.border = negrito, borda
    c = res.cell(row=tot, column=7, value=f"=IF(B{tot}=0,0,(C{tot}+D{tot})/B{tot})")
    c.font, c.border, c.number_format = negrito, borda, "0.0%"
    res.cell(row=tot + 2, column=1,
             value="Contagens calculadas a partir da coluna Status (Q) da aba Revisao.").font = Font(name=F, size=9, italic=True)
    for col, w in zip("ABCDEFG", [24, 9, 10, 11, 10, 10, 11]):
        res.column_dimensions[col].width = w

    caminho.parent.mkdir(parents=True, exist_ok=True)
    wb.save(caminho)


def destino_seguro(caminho: Path) -> Path:
    """Nunca sobrescreve uma planilha aberta (no Excel) ou com decisões ainda não importadas:
    nesses casos devolve um nome novo, com data e hora."""
    from datetime import datetime

    from openpyxl import load_workbook

    if not caminho.exists():
        return caminho
    try:
        with open(caminho, "r+b"):
            pass
        ws = load_workbook(caminho, read_only=True)["Revisao"]
        preenchida = any(r[10] not in (None, "") for r in ws.iter_rows(min_row=2, values_only=True) if len(r) > 10)
    except (PermissionError, OSError):
        preenchida = True  # aberta em outro programa
    except Exception:  # noqa: BLE001 - arquivo estranho: não arrisca
        preenchida = True
    if not preenchida:
        return caminho
    return caminho.with_name(f"{caminho.stem}_{datetime.now():%Y%m%d-%H%M}{caminho.suffix}")


def planilha_mais_recente(pasta: Path) -> Path:
    arqs = sorted(Path(pasta).glob("revisao_pendencias*.xlsx"), key=lambda p: p.stat().st_mtime)
    if not arqs:
        raise FileNotFoundError(f"Nenhuma revisao_pendencias*.xlsx em {pasta}")
    return arqs[-1]


# ---------------------------------------------------------------------------
# Importação
# ---------------------------------------------------------------------------
def _decidir(decisao, outro, c1, c2, c3) -> tuple[str, str | None]:
    """Mesma lógica das colunas O e Q da planilha, sem depender do Excel."""
    d = (decisao or "").strip()
    if d in ("", "Não sei"):
        return "Pendente", None
    if d == "Não é docente do quadro":
        return "Descartar", None
    escolha = {"Candidato 1": c1, "Candidato 2": c2, "Candidato 3": c3}.get(d)
    if d == "Outro SIAPE":
        escolha = str(outro).strip() if outro not in (None, "") else ""
        if escolha.endswith(".0"):
            escolha = escolha[:-2]
    if not escolha:
        return "Falta SIAPE", None
    return "Vincular", str(escolha).strip()


def importar(planilha: Path, dir_curadoria: Path, log=print) -> dict:
    from openpyxl import load_workbook

    wb = load_workbook(planilha)
    validos = {str(r[0]).strip() for r in wb["Docentes"].iter_rows(min_row=2, values_only=True) if r[0]}
    ws = wb["Revisao"]
    vinculos, descartes, problemas = [], [], []
    hoje = date.today().isoformat()
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[0] is None:
            continue
        num, decisao, outro, justif, revisor = r[0], r[10], r[11], r[12], r[13]
        tipo, valores, c1, c2, c3 = r[17], r[18], r[19], r[20], r[21]
        status, siape = _decidir(decisao, outro, c1, c2, c3)
        if status == "Pendente":
            continue
        if status == "Falta SIAPE" or (status == "Vincular" and siape not in validos):
            problemas.append(f"linha {num}: {status if status != 'Vincular' else f'SIAPE {siape} não é do quadro'}")
            continue
        for v in str(valores).split(","):
            reg = dict(tipo_identificador=tipo, valor=v.strip(), justificativa=justif or "",
                       revisado_por=revisor or "", data=hoje)
            if status == "Vincular":
                vinculos.append({**reg, "siape": siape})
            else:
                descartes.append(reg)

    dir_curadoria.mkdir(parents=True, exist_ok=True)

    def mesclar(arq: Path, novos: list[dict], cols: list[str]) -> int:
        atual = pd.read_csv(arq, sep=";", dtype=str) if arq.exists() and arq.stat().st_size else pd.DataFrame(columns=cols)
        novo = pd.DataFrame(novos, columns=cols)
        chave = ["tipo_identificador", "valor"]
        if not novo.empty:
            atual = atual[~atual.set_index(chave).index.isin(novo.set_index(chave).index)]
        final = pd.concat([atual.reindex(columns=cols), novo], ignore_index=True)
        final.to_csv(arq, sep=";", index=False, encoding="utf-8")
        return len(final)

    cols_v = ["tipo_identificador", "valor", "siape", "justificativa", "revisado_por", "data"]
    cols_d = ["tipo_identificador", "valor", "justificativa", "revisado_por", "data"]
    # uma decisão nova sobre a mesma chave substitui a anterior, inclusive trocando vínculo por descarte
    chaves_v = {(d["tipo_identificador"], d["valor"]) for d in vinculos}
    chaves_d = {(d["tipo_identificador"], d["valor"]) for d in descartes}
    total_v = mesclar(dir_curadoria / "vinculos_manuais.csv", vinculos, cols_v)
    total_d = mesclar(dir_curadoria / "descartes.csv", descartes, cols_d)
    for arq, remover in ((dir_curadoria / "vinculos_manuais.csv", chaves_d),
                         (dir_curadoria / "descartes.csv", chaves_v)):
        df = pd.read_csv(arq, sep=";", dtype=str)
        manter = ~df.set_index(["tipo_identificador", "valor"]).index.isin(list(remover))
        df[manter].to_csv(arq, sep=";", index=False, encoding="utf-8")
    log(f"{len(vinculos)} vínculos e {len(descartes)} descartes importados "
        f"(arquivo com {total_v} vínculos e {total_d} descartes no total).")
    for p in problemas:
        log("  ignorado: " + p)
    return {"vinculos": len(vinculos), "descartes": len(descartes), "problemas": problemas}


def carregar_descartes(caminho: Path | None) -> set[tuple[str, str]]:
    if not caminho or not Path(caminho).exists() or not Path(caminho).stat().st_size:
        return set()
    df = pd.read_csv(caminho, sep=";", dtype=str).dropna(subset=["tipo_identificador", "valor"])
    return set(zip(df["tipo_identificador"], df["valor"]))


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Curadoria humana de vínculos pendentes.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    imp = sub.add_parser("importar", help="importa as decisões de uma planilha de revisão")
    imp.add_argument("planilha", type=Path, help="planilha de revisão preenchida")
    imp.add_argument("--curadoria", type=Path, default=Path(__file__).resolve().parents[1] / "curadoria")
    a = ap.parse_args(argv)
    r = importar(a.planilha, a.curadoria)
    return 1 if r["problemas"] else 0


if __name__ == "__main__":
    sys.exit(main())
