"""
Normaliza os nomes de coluna de uma planilha de fornecedor para os nomes
lógicos internos do pipeline (ver config.COLUMN_ALIASES).

Isso resolve o problema relatado: a coluna-chave de cruzamento é sempre a
mesma coisa (o "Código" do produto), mas o NOME dela muda de fornecedor
para fornecedor: "Código", "Cod.", "CÓDIGO", "Codigo"...
"""
from __future__ import annotations

import re
import unicodedata

import pandas as pd

from ..config import COLUMN_ALIASES


def _strip_accents_lower(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text).strip().lower()


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Retorna uma cópia do DataFrame com as colunas renomeadas para os nomes
    lógicos definidos em COLUMN_ALIASES sempre que houver correspondência.
    Colunas sem correspondência mantêm o nome original (normalizado,
    sem acento/maiúscula, para consistência).
    """
    # Monta um mapa reverso: alias_normalizado -> nome_logico
    alias_to_logical: dict[str, str] = {}
    for logical_name, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            alias_to_logical[_strip_accents_lower(alias)] = logical_name

    rename_map: dict[str, str] = {}
    for col in df.columns:
        col_str = str(col)
        normalized = _strip_accents_lower(col_str)
        rename_map[col] = alias_to_logical.get(normalized, normalized)

    return df.rename(columns=rename_map)


def find_key_column(df: pd.DataFrame, logical_key: str) -> str:
    """
    Garante que a coluna lógica (ex.: 'codigo') existe após normalização e
    devolve seu nome. Levanta erro claro se não encontrar — melhor falhar
    aqui do que produzir um merge silenciosamente errado.
    """
    if logical_key in df.columns:
        return logical_key
    raise KeyError(
        f"Coluna lógica '{logical_key}' não encontrada após normalização. "
        f"Colunas disponíveis: {list(df.columns)}. "
        f"Adicione o nome real da coluna em config.COLUMN_ALIASES['{logical_key}']."
    )
