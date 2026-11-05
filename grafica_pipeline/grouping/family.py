"""
Agrupa linhas cruas do fornecedor (1 linha = 1 código + 1 quantidade + 1
preço de lote) em ProductFamily (1 produto Odoo = N faixas de quantidade).

Decisão de arquitetura (validada contra os dados reais do fornecedor):
a chave de agrupamento é (descrição completa + tamanho). NÃO é papel isolado,
nem papel+gramatura — porque cores/verniz/laminação mudam o preço e podem
ter conjuntos de quantidade completamente diferentes entre si (ex.:
"COUCHE BRILHO 300g SEM VERNIZ" vende a partir de 500un, mas
"COUCHE BRILHO 300g LAM SOFT TOUCH" vende a partir de 50un).

Usar Attributes (Odoo product.attribute + variantes automáticas) para gerar
essas combinações foi descartado de propósito: geraria centenas de variantes
"fantasma" que o fornecedor não vende. Cada família aqui vira exatamente
1 product.template real, sem combinação inventada.
"""
from __future__ import annotations

import re
import unicodedata
from collections import OrderedDict, defaultdict

import pandas as pd

from ..extraction.attributes import extract_all
from ..models import ProductAttributes, ProductFamily, QuantityTier
from ..normalize.currency import parse_brl


def _family_key(descricao_detalhada: str, tam: str) -> str:
    return f"{descricao_detalhada.strip().upper()}||{str(tam).strip().upper()}"


def _slug(text: str, max_len: int = 4) -> str:
    """Ex.: 'Cartões de Visita' -> 'CART'. Usado como prefixo do SKU interno."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^A-Za-z]", "", text.split()[0]) if text.split() else "PROD"
    return (text or "PROD").upper()[:max_len]


def assign_internal_skus(families: list[ProductFamily], registry=None) -> None:
    """
    Atribui a cada família um SKU PRÓPRIO (Estúdio Refação), nunca um
    código de fornecedor.

    Se `registry` (SkuRegistry) for passado, o SKU é estável entre
    execuções: a mesma combinação de produto sempre recebe o mesmo código,
    o que faz reimportações no Odoo atualizarem o produto existente em vez
    de criar um novo. Sem registry, gera um contador local (só serve para
    testes rápidos e exemplos isolados — não usar para dados que vão
    sobre no Odoo mais de uma vez).
    Modifica as famílias in-place (define family.internal_sku).
    """
    local_counters: dict[str, int] = defaultdict(int)
    for fam in families:
        prefix = _slug(fam.attributes.subcategoria or fam.categoria)
        if registry is not None:
            fam.internal_sku = registry.get_or_create(fam.family_key, prefix)
        else:
            local_counters[prefix] += 1
            fam.internal_sku = f"{prefix}-{local_counters[prefix]:04d}"


def build_families(
    df: pd.DataFrame,
    *,
    fornecedor: str = "",
    registry=None,
) -> list[ProductFamily]:
    """
    Recebe o DataFrame já normalizado e cruzado (merge_supplier_sheets) e
    devolve a lista de ProductFamily prontas para exportação ao Odoo.

    Só monta CUSTO por faixa de quantidade — nenhum preço de venda é
    calculado aqui de propósito. Margem é decisão de negócio e fica 100%
    nas listas de preço do Odoo (por categoria, como já é usado hoje).

    `registry` (SkuRegistry): quando passado, garante SKU estável entre
    execuções (ver grouping/family.assign_internal_skus).
    """
    families: "OrderedDict[str, ProductFamily]" = OrderedDict()

    for _, row in df.iterrows():
        qtde_raw = row.get("qtde")
        try:
            qtde = int(float(str(qtde_raw).replace(",", ".")))
        except (ValueError, TypeError):
            continue  # linha inválida/lixo (ex.: cabeçalho repetido que escapou do loader)
        if qtde <= 0:
            continue

        descricao = str(row["descricao_detalhada"])
        tam = str(row.get("tam", ""))
        categoria = str(row.get("categoria", ""))
        cores = str(row.get("cores", ""))
        preco_total = parse_brl(row["preco"])
        codigo = str(row["codigo"])
        prazo = row.get("prazo")

        key = _family_key(descricao, tam)

        if key not in families:
            attrs: ProductAttributes = extract_all(descricao, cores, categoria, tam)
            families[key] = ProductFamily(
                family_key=key,
                categoria=categoria,
                descricao_base=descricao,
                tam=tam,
                attributes=attrs,
                fornecedor=fornecedor,
            )

        custo_unitario = round(preco_total / qtde, 4) if qtde else 0.0
        tier = QuantityTier(
            min_qty=qtde,
            custo_unitario=custo_unitario,
            codigo_fornecedor=codigo,
            prazo=float(prazo) if prazo not in (None, "", "nan") and pd.notna(prazo) else None,
        )
        families[key].add_tier(tier)

    result = list(families.values())
    assign_internal_skus(result, registry=registry)
    return result
