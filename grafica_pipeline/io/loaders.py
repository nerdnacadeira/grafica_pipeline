"""
Carregamento de planilhas de fornecedor para DataFrame, independente da
extensão declarada no nome do arquivo.

Uso:
    from grafica_pipeline.io.loaders import load_spreadsheet
    df = load_spreadsheet("tabelaprecozap.xls")   # detecta sozinho que é HTML

Se um fornecedor novo mandar um formato ainda não mapeado, o erro levantado
aqui já diz exatamente qual formato foi detectado — facilita saber o que
precisa ser suportado, em vez de um traceback genérico do pandas.
"""
from __future__ import annotations

from io import StringIO
from pathlib import Path

import pandas as pd

from .detector import FileFormat, sniff_format


class UnsupportedSpreadsheetFormat(Exception):
    pass


def _decode_strict(raw: bytes, encodings: tuple[str, ...]) -> str:
    """
    Decodifica bytes tentando cada encoding em modo estrito (levanta erro em
    byte inválido). Isso importa porque tabelas HTML de sistemas legados
    quase sempre vêm em latin-1/cp1252 (por causa de acentuação em
    português) — e um decode "solto" em utf-8 não levanta erro, só troca
    os acentos por caracteres de substituição (�) silenciosamente.
    """
    last_error: Exception | None = None
    for enc in encodings:
        try:
            return raw.decode(enc)
        except UnicodeDecodeError as exc:
            last_error = exc
    raise UnsupportedSpreadsheetFormat(
        f"Não foi possível decodificar o conteúdo com nenhum dos "
        f"encodings {encodings}: {last_error}"
    )


def _drop_repeated_header_rows(df: pd.DataFrame) -> pd.DataFrame:
    """
    Tabelas HTML de sistemas legados costumam repetir a linha de cabeçalho
    no meio dos dados toda vez que a categoria muda (comum em relatórios
    web exportados por seção). Remove linhas cujo conteúdo é idêntico ao
    nome das colunas.
    """
    header_as_row = [str(c) for c in df.columns]
    mask = ~(df.astype(str).eq(header_as_row).all(axis=1))
    removed = (~mask).sum()
    if removed:
        import logging
        logging.getLogger(__name__).warning(
            "%d linha(s) de cabeçalho repetido removida(s) dos dados.", removed
        )
    return df[mask].reset_index(drop=True)


def _flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Tabelas HTML com linhas de título mescladas (colspan) viram um
    MultiIndex de colunas no pandas. Fica só o nível mais profundo
    (o nome de coluna "de verdade"), que é sempre o último.
    """
    if isinstance(df.columns, pd.MultiIndex):
        df = df.copy()
        df.columns = [col[-1] for col in df.columns]
    return df


def load_spreadsheet(
    path: str | Path,
    *,
    html_table_index: int = 0,
    skiprows: int = 0,
    encoding_fallbacks: tuple[str, ...] = ("utf-8", "iso-8859-1", "cp1252"),
) -> pd.DataFrame:
    """
    Detecta o formato real do arquivo e retorna um DataFrame pandas.

    `skiprows` só é aplicado a XLSX/XLS binário reais (planilhas que às
    vezes têm linhas de título antes do cabeçalho de verdade). Tabelas HTML
    já vêm "limpas" pelo pandas.read_html.
    """
    path = Path(path)
    fmt = sniff_format(path)

    if fmt is FileFormat.XLSX:
        return pd.read_excel(path, engine="openpyxl", skiprows=skiprows)

    if fmt is FileFormat.XLS_BINARY:
        return pd.read_excel(path, engine="xlrd", skiprows=skiprows)

    if fmt is FileFormat.HTML_TABLE:
        raw = path.read_bytes()
        text = _decode_strict(raw, encoding_fallbacks)
        tables = pd.read_html(StringIO(text))
        df = tables[html_table_index]
        df = _flatten_columns(df)
        return _drop_repeated_header_rows(df)

    if fmt is FileFormat.CSV:
        last_error = None
        for enc in encoding_fallbacks:
            try:
                return pd.read_csv(path, encoding=enc, sep=None, engine="python")
            except Exception as exc:  # noqa: BLE001
                last_error = exc
        raise UnsupportedSpreadsheetFormat(
            f"Não foi possível ler '{path.name}' como CSV: {last_error}"
        )

    raise UnsupportedSpreadsheetFormat(
        f"Formato de '{path.name}' não reconhecido (magic bytes/conteúdo "
        f"não bateram com XLSX, XLS binário, HTML ou CSV). Abra o arquivo "
        f"manualmente para identificar o formato e adicione suporte em "
        f"io/detector.py + io/loaders.py."
    )
