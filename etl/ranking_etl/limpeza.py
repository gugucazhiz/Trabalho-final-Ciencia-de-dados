"""Leitura e padronização dos CSVs do dados.ufrn.br.

Regras gerais: tudo é lido como texto (os ids têm zeros e tamanhos variados),
espaços de preenchimento são removidos, strings vazias viram NA e datas
aceitam os três formatos encontrados no portal.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

# Sufixos que distinguem pessoas ("RAIMUNDO SILVA" != "RAIMUNDO SILVA JUNIOR"):
# nunca são removidos, só têm a abreviação canonizada.
_PARTICULAS = {"DE", "DA", "DO", "DAS", "DOS", "E"}
_SUFIXOS = {"JR": "JUNIOR", "JUN": "JUNIOR", "FO": "FILHO", "FLH": "FILHO", "NT": "NETO",
            "SOB": "SOBRINHO"}


def sem_acento(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")


def normalizar_texto(valor) -> str | float:
    """Caixa alta, sem acento, espaços colapsados. NA continua NA."""
    if valor is None or (isinstance(valor, float) and np.isnan(valor)) or valor is pd.NA:
        return np.nan
    s = " ".join(sem_acento(str(valor)).upper().split())
    return s or np.nan


def normalizar_nome(valor) -> str | float:
    """Chave de comparação de nomes: sem acento, só letras, sufixos preservados."""
    s = normalizar_texto(valor)
    if not isinstance(s, str):
        return np.nan
    s = re.sub(r"[^A-Z ]", " ", s.replace("'", ""))
    tokens = s.split()
    if len(tokens) > 1 and tokens[-1] in _SUFIXOS:
        tokens[-1] = _SUFIXOS[tokens[-1]]
    s = " ".join(tokens)
    return s or np.nan


def chave_blocking(nome_normalizado: str) -> str:
    """Chave grossa para limitar comparações fuzzy: primeiro + último token sem partículas."""
    tokens = [t for t in str(nome_normalizado).split() if t not in _PARTICULAS]
    if not tokens:
        return ""
    return f"{tokens[0]}|{tokens[-1]}"


_FORMATOS_DATA = ("%Y/%m/%d %H:%M:%S.%f", "%Y/%m/%d", "%d/%m/%Y", "%Y-%m-%d")


def para_data(serie: pd.Series) -> pd.Series:
    """Converte as variações de data do portal. Datas absurdas (ex.: 2107) viram NaT."""
    s = serie.astype("string").str.strip().str.slice(0, 26)
    resultado = pd.Series(pd.NaT, index=serie.index, dtype="datetime64[ns]")
    pendente = s.notna()
    for fmt in _FORMATOS_DATA:
        if not pendente.any():
            break
        tentativa = pd.to_datetime(s[pendente], format=fmt, errors="coerce")
        ok = tentativa.notna()
        resultado.loc[tentativa[ok].index] = tentativa[ok]
        pendente.loc[tentativa[ok].index] = False
    fora = (resultado < pd.Timestamp("1950-01-01")) | (resultado > pd.Timestamp("2100-01-01"))
    resultado[fora] = pd.NaT
    return resultado


def para_numero(serie: pd.Series) -> pd.Series:
    """Números com vírgula ou ponto decimal ('1308,79', '21.0')."""
    s = serie.astype("string").str.strip().str.replace(",", ".", regex=False)
    return pd.to_numeric(s, errors="coerce")


def ler_csv(caminho: Path | str, usecols=None) -> pd.DataFrame:
    """Lê CSV do portal (separador ';', UTF-8) com tudo como texto limpo."""
    df = pd.read_csv(
        caminho, sep=";", dtype=str, encoding="utf-8", usecols=usecols,
        keep_default_na=False, na_values=[""], on_bad_lines="warn",
    )
    df.columns = [c.strip().strip('"') for c in df.columns]
    for col in df.columns:
        s = df[col].astype("string").str.strip().str.strip('"').str.strip()
        df[col] = s.mask(s.isin(["", "null", "NULL", "None"]))
    return df


def ler_varios(caminhos: list[Path], usecols=None) -> pd.DataFrame:
    if not caminhos:
        return pd.DataFrame(columns=usecols or [])
    return pd.concat([ler_csv(c, usecols) for c in caminhos], ignore_index=True)
