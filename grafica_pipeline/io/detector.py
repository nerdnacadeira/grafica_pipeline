"""
Detecção do formato REAL de um arquivo de planilha, ignorando a extensão.

Motivo de existir: fornecedores exportam tabelas de sistemas web antigos e
salvam como ".xls" quando na verdade o conteúdo é uma tabela HTML. O Excel
de mercado abre isso na cara dura (ele também sniffa o conteúdo), mas
`pandas.read_excel` não — e explode com um erro genérico de "engine".

Este módulo faz o mesmo tipo de sniff que o Excel faz: olha os primeiros
bytes/conteúdo do arquivo e decide o formato de verdade.
"""
from __future__ import annotations

import enum
from pathlib import Path


class FileFormat(enum.Enum):
    XLSX = "xlsx"          # zip / Office Open XML (magic PK\x03\x04)
    XLS_BINARY = "xls"      # OLE2 binário antigo (magic D0CF11E0)
    HTML_TABLE = "html"     # tabela HTML disfarçada de .xls/.xlsx (comum em painéis web)
    CSV = "csv"
    UNKNOWN = "unknown"


_XLSX_MAGIC = b"PK\x03\x04"
_OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def sniff_format(path: str | Path) -> FileFormat:
    """Lê os primeiros bytes/linhas do arquivo e retorna o formato real."""
    path = Path(path)
    with open(path, "rb") as f:
        head = f.read(4096)

    if head.startswith(_XLSX_MAGIC):
        return FileFormat.XLSX
    if head.startswith(_OLE_MAGIC):
        return FileFormat.XLS_BINARY

    # Tenta decodificar como texto (a maioria dos exports "falsos xls" vem
    # em latin-1/iso-8859-1 por causa de acentos em português).
    text_head = None
    for enc in ("utf-8", "iso-8859-1", "cp1252"):
        try:
            text_head = head.decode(enc)
            break
        except UnicodeDecodeError:
            continue

    if text_head is None:
        return FileFormat.UNKNOWN

    lowered = text_head.lower()
    if "<table" in lowered or "<html" in lowered or "<tr" in lowered:
        return FileFormat.HTML_TABLE

    # Heurística simples de CSV: várias vírgulas/;  na primeira linha e
    # nenhuma marca binária.
    first_line = text_head.splitlines()[0] if text_head.splitlines() else ""
    if first_line.count(",") >= 2 or first_line.count(";") >= 2:
        return FileFormat.CSV

    return FileFormat.UNKNOWN
