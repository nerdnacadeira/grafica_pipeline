"""
Parser tolerante de valores monetários vindos de planilhas de fornecedor.

Aceita tanto números já numéricos (de um .xlsx real, ex.: 16.5) quanto
texto formatado em moeda BR (ex.: "R$ 16,50", vindo de tabelas HTML).
"""
from __future__ import annotations

import re

_CURRENCY_CLEAN_PATTERN = re.compile(r"[^\d,.-]")


def parse_brl(value) -> float:
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)

    text = _CURRENCY_CLEAN_PATTERN.sub("", str(value)).strip()
    if not text:
        return 0.0

    # Formato BR: "1.234,56" -> remove separador de milhar, troca vírgula por ponto
    if "," in text:
        text = text.replace(".", "").replace(",", ".")

    try:
        return float(text)
    except ValueError:
        return 0.0
