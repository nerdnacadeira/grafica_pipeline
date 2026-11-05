"""
Gera os arquivos de importação para o Odoo 17.

SÃO SÓ DOIS ARQUIVOS PRINCIPAIS (o Odoo importa um "tipo de cadastro" por
arquivo, mas aceita linhas filhas dentro do mesmo arquivo):

1_produtos_e_fornecedor.csv   -> importar em PRODUTOS (product.template)
    Cada produto ocupa 1 linha + 1 linha extra por faixa de quantidade
    adicional. As colunas "seller_ids/..." são o cadastro do fornecedor
    (código do fornecedor, quantidade mínima, custo, prazo). A coluna
    service_to_purchase liga "Subcontratar serviço" — o Odoo exige que o
    fornecedor venha junto no mesmo registro, por isso está tudo no mesmo
    arquivo.

2_lista_de_custo.csv          -> importar em LISTAS DE PREÇOS (product.pricelist)
    Cria (ou atualiza) a lista "Custo - <fornecedor>" já com o custo
    unitário de cada faixa de quantidade. O Odoo 17 não permite importar
    regras de preço pela tela de produtos (product.template não tem o
    campo item_ids), por isso este é um arquivo à parte.

Cada linha filha leva um ID externo próprio (seller_ids/id, item_ids/id).
É isso que faz uma reimportação ATUALIZAR o custo em vez de duplicar linhas:
no código do Odoo 17, linha filha com ID já existente vira "atualizar",
sem ID (ou ID novo) vira "criar" (ir_fields._str_to_one2many).

Regras fixas dos produtos terceirizados (config.ODOO_THIRD_PARTY_DEFAULTS):
  - Tipo Serviço (única forma de usar "Subcontratar serviço" no Odoo 17)
  - Empresa: Estúdio Refação
  - Fornecedor preenchido a partir do nome informado na execução
  - default_code = SKU PRÓPRIO; códigos do fornecedor ficam em
    seller_ids/product_code, um por faixa (nunca perdidos)
"""
from __future__ import annotations

import csv
import logging
import re
import unicodedata
from pathlib import Path

from ..config import ODOO_CATEGORY_PREFIX, ODOO_THIRD_PARTY_DEFAULTS
from ..models import ProductFamily

logger = logging.getLogger(__name__)


def _build_name(family: ProductFamily) -> str:
    a = family.attributes
    parts = [family.attributes.subcategoria or family.categoria]
    if a.material:
        parts.append(a.material)
    if a.gramatura:
        parts.append(a.gramatura)
    if a.acabamento and a.acabamento != "Sem Verniz":
        parts.append(a.acabamento)
    if a.cores_impressao:
        parts.append(a.cores_impressao)
    if family.tam:
        parts.append(f"({family.tam}mm)")
    return " ".join(parts)


def _categoria_odoo(fam: ProductFamily) -> str:
    return f"{ODOO_CATEGORY_PREFIX}{fam.attributes.subcategoria or fam.categoria}"


def _slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_").lower()


def _product_xmlid(fam: ProductFamily) -> str:
    return f"product_{fam.default_code}"


def _check_unique(ids: list[str], what: str) -> None:
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        logger.warning(
            "IDs repetidos em %s (a linha repetida sobrescreveria a anterior no Odoo): %s",
            what, sorted(dup)[:10],
        )


# ---------------------------------------------------------------------------
# Arquivo 1: produtos + fornecedor (+ Subcontratar serviço)
# ---------------------------------------------------------------------------
def export_products_csv(families: list[ProductFamily], path: str | Path) -> None:
    fieldnames = [
        # --- dados do produto (só na 1ª linha de cada produto) ---
        "id", "name", "default_code", "categ_id", "detailed_type",
        "company_id", "purchase_ok", "sale_ok", "invoice_policy",
        "uom_id", "uom_po_id", "service_to_purchase",
        # --- fornecedor, 1 linha por faixa de quantidade ---
        "seller_ids/id", "seller_ids/partner_id", "seller_ids/product_code",
        "seller_ids/product_name", "seller_ids/min_qty", "seller_ids/price",
        "seller_ids/delay",
    ]
    seller_ids: list[str] = []
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for fam in families:
            tiers = fam.sorted_tiers()
            if not tiers:
                continue  # sem faixa não há fornecedor: o Odoo recusaria "Subcontratar serviço"
            for i, tier in enumerate(tiers):
                row = {k: "" for k in fieldnames}
                if i == 0:
                    row.update({
                        "id": _product_xmlid(fam),
                        "name": _build_name(fam),
                        "default_code": fam.default_code,
                        "categ_id": _categoria_odoo(fam),
                        "detailed_type": ODOO_THIRD_PARTY_DEFAULTS["detailed_type"],
                        "company_id": ODOO_THIRD_PARTY_DEFAULTS["company_id"],
                        "purchase_ok": ODOO_THIRD_PARTY_DEFAULTS["purchase_ok"],
                        "sale_ok": ODOO_THIRD_PARTY_DEFAULTS["sale_ok"],
                        "invoice_policy": ODOO_THIRD_PARTY_DEFAULTS["invoice_policy"],
                        "uom_id": ODOO_THIRD_PARTY_DEFAULTS["uom"],
                        "uom_po_id": ODOO_THIRD_PARTY_DEFAULTS["uom"],
                        "service_to_purchase": 1,
                    })
                sid = f"seller_{fam.default_code}_{tier.codigo_fornecedor}"
                seller_ids.append(sid)
                row.update({
                    "seller_ids/id": sid,
                    "seller_ids/partner_id": fam.fornecedor,
                    "seller_ids/product_code": tier.codigo_fornecedor,
                    "seller_ids/product_name": _build_name(fam),
                    "seller_ids/min_qty": tier.min_qty,
                    "seller_ids/price": tier.custo_unitario,
                    "seller_ids/delay": int(tier.prazo) if tier.prazo is not None else "",
                })
                writer.writerow(row)
    _check_unique(seller_ids, "seller_ids/id")


def _tiers_for_cost_list(fam: ProductFamily):
    """
    Se o fornecedor lista 2+ códigos para a mesma especificação E a mesma
    quantidade, o Odoo escolhe o MENOR preço na compra (product.supplierinfo).
    A lista de custo segue a mesma regra, para custo e compra não divergirem.
    Devolve (faixas_escolhidas, conflitos).
    """
    by_qty: dict[int, list] = {}
    for t in fam.sorted_tiers():
        by_qty.setdefault(t.min_qty, []).append(t)
    chosen, conflicts = [], []
    for qty, ts in by_qty.items():
        best = min(ts, key=lambda t: t.custo_unitario)
        chosen.append(best)
        if len(ts) > 1:
            conflicts.append({
                "sku": fam.default_code, "produto": _build_name(fam), "quantidade": qty,
                "codigos_fornecedor": " | ".join(t.codigo_fornecedor for t in ts),
                "custos_unitarios": " | ".join(f"{t.custo_unitario:.4f}" for t in ts),
                "usado_na_lista_de_custo": best.codigo_fornecedor,
            })
    return chosen, conflicts


def export_conflicts_csv(families: list[ProductFamily], path: str | Path) -> int:
    rows = [c for fam in families for c in _tiers_for_cost_list(fam)[1]]
    if rows:
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    return len(rows)


# ---------------------------------------------------------------------------
# Arquivo 2: lista de preços de CUSTO, com as regras por faixa de quantidade
# ---------------------------------------------------------------------------
def export_cost_pricelist_csv(families: list[ProductFamily], path: str | Path) -> None:
    """
    Uma lista por fornecedor ("Custo - <fornecedor>"). applied_on=1_product é
    obrigatório: sem ele o Odoo trata a regra como GLOBAL (valeria para todos
    os produtos). O mesmo id da lista é reutilizado entre segmentos
    (cartões, folheteria...): importar o segundo segmento acrescenta as
    regras novas na mesma lista, sem criar lista duplicada.
    """
    fieldnames = [
        "id", "name", "company_id",
        "item_ids/id", "item_ids/applied_on", "item_ids/product_tmpl_id/id",
        "item_ids/min_quantity", "item_ids/compute_price", "item_ids/fixed_price",
    ]
    item_ids: list[str] = []
    first = True
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for fam in families:
            for tier in _tiers_for_cost_list(fam)[0]:
                row = {k: "" for k in fieldnames}
                if first:
                    row.update({
                        "id": f"pricelist_custo_{_slug(fam.fornecedor)}",
                        "name": f"Custo - {fam.fornecedor}",
                        "company_id": ODOO_THIRD_PARTY_DEFAULTS["company_id"],
                    })
                    first = False
                iid = f"custo_{fam.default_code}_{tier.codigo_fornecedor}"
                item_ids.append(iid)
                row.update({
                    "item_ids/id": iid,
                    "item_ids/applied_on": "1_product",
                    "item_ids/product_tmpl_id/id": f"__import__.{_product_xmlid(fam)}",
                    "item_ids/min_quantity": tier.min_qty,
                    "item_ids/compute_price": "fixed",
                    "item_ids/fixed_price": tier.custo_unitario,
                })
                writer.writerow(row)
    _check_unique(item_ids, "item_ids/id")


# ---------------------------------------------------------------------------
# Opcional: campos x_ do módulo refacao_grafica (só se existirem lá)
# ---------------------------------------------------------------------------
def export_extra_attributes_csv(families: list[ProductFamily], path: str | Path) -> None:
    fieldnames = ["id", "x_material", "x_gramatura", "x_acabamento", "x_dobras",
                  "x_subcategoria", "x_codigos_fornecedor"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for fam in families:
            writer.writerow({
                "id": _product_xmlid(fam),
                "x_material": fam.attributes.material or "",
                "x_gramatura": fam.attributes.gramatura or "",
                "x_acabamento": fam.attributes.acabamento or "",
                "x_dobras": fam.attributes.dobras or "",
                "x_subcategoria": fam.attributes.subcategoria or "",
                "x_codigos_fornecedor": fam.codigos_fornecedor_todos,
            })


def export_categories_txt(families: list[ProductFamily], path: str | Path) -> None:
    """Lista das categorias que o arquivo 1 usa — todas precisam existir no Odoo."""
    cats = sorted({_categoria_odoo(f) for f in families})
    Path(path).write_text("\n".join(cats) + "\n", encoding="utf-8")


def export_all(families: list[ProductFamily], output_dir: str | Path) -> dict[str, Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "opcional").mkdir(exist_ok=True)
    paths = {
        "1_produtos_e_fornecedor": output_dir / "1_produtos_e_fornecedor.csv",
        "2_lista_de_custo": output_dir / "2_lista_de_custo.csv",
        "categorias_usadas": output_dir / "categorias_usadas.txt",
        "opcional_atributos_extras": output_dir / "opcional" / "atributos_extras.csv",
    }
    export_products_csv(families, paths["1_produtos_e_fornecedor"])
    export_cost_pricelist_csv(families, paths["2_lista_de_custo"])
    export_categories_txt(families, paths["categorias_usadas"])
    export_extra_attributes_csv(families, paths["opcional_atributos_extras"])
    n = export_conflicts_csv(families, output_dir / "avisos_codigos_duplicados.csv")
    if n:
        paths["avisos_codigos_duplicados"] = output_dir / "avisos_codigos_duplicados.csv"
        logger.warning("%d quantidade(s) com 2+ códigos do fornecedor — veja avisos_codigos_duplicados.csv", n)
    else:
        (output_dir / "avisos_codigos_duplicados.csv").unlink(missing_ok=True)
    return paths
