"""
Cruza a planilha simplificada do fornecedor (a que chega pronta, com preço
e quantidade) com a planilha detalhada (copiada do site, com a descrição
completa incluindo verniz/laminação/hotstamping) usando a coluna Código
como chave única.

Regra de negócio confirmada com o Missun: a CHAVE é sempre "Código",
independente de como a coluna se chama em cada planilha — isso já é
resolvido antes deste módulo, por normalize.columns.normalize_columns.
"""
from __future__ import annotations

import logging

import pandas as pd

from ..config import MATCH_KEY

logger = logging.getLogger(__name__)


def _clean_key(series: pd.Series) -> pd.Series:
    """
    Normaliza o código para comparação. Códigos só de dígitos ignoram zeros à
    esquerda e o ".0" que o Excel acrescenta: a planilha do fornecedor traz
    "0001" e a do site traz 1 (o Excel apaga os zeros) — são o mesmo código.
    """
    s = series.astype(str).str.strip().str.upper()
    s = s.str.replace(r"\.0$", "", regex=True)
    so_digitos = s.str.fullmatch(r"\d+")
    sem_zeros = s.str.lstrip("0").replace("", "0")
    return s.where(~so_digitos, sem_zeros)


def merge_supplier_sheets(
    df_simplificada: pd.DataFrame,
    df_detalhada: pd.DataFrame,
    *,
    descricao_detalhada_col: str = "descricao_detalhada",
) -> pd.DataFrame:
    """
    Retorna a planilha simplificada enriquecida com a coluna
    'descricao_detalhada' vinda da planilha do site, casada pelo Código.

    Linhas da simplificada sem correspondência na detalhada NÃO são
    descartadas — ficam com descricao_detalhada vazia e um aviso é logado,
    para que nada seja perdido silenciosamente na importação.
    """
    df_simplificada = df_simplificada.copy()
    df_detalhada = df_detalhada.copy()

    df_simplificada["_key"] = _clean_key(df_simplificada[MATCH_KEY])
    df_detalhada["_key"] = _clean_key(df_detalhada[MATCH_KEY])

    duplicated = df_detalhada[df_detalhada.duplicated("_key", keep=False)]
    if not duplicated.empty:
        logger.warning(
            "%d código(s) duplicado(s) na planilha detalhada; mantendo a "
            "primeira ocorrência de cada: %s",
            duplicated["_key"].nunique(),
            sorted(duplicated["_key"].unique().tolist()),
        )

    desc_map = (
        df_detalhada.drop_duplicates(subset="_key")
        .set_index("_key")[descricao_detalhada_col]
    )

    df_simplificada["descricao_detalhada"] = df_simplificada["_key"].map(desc_map)

    missing = df_simplificada[df_simplificada["descricao_detalhada"].isna()]
    if not missing.empty:
        logger.warning(
            "%d código(s) da planilha simplificada sem correspondência na "
            "planilha detalhada (descrição detalhada ficará vazia): %s",
            len(missing),
            sorted(missing["_key"].unique().tolist()),
        )
        # fallback: usa a descrição simplificada quando não há detalhada
        if "descricao_simples" in df_simplificada.columns:
            df_simplificada.loc[missing.index, "descricao_detalhada"] = (
                df_simplificada.loc[missing.index, "descricao_simples"]
            )

    return df_simplificada.drop(columns=["_key"])
