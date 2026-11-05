"""
Pipeline completo: das duas planilhas cruas do fornecedor até os 3 CSVs
prontos para importar no Odoo.

Uso básico:

    from grafica_pipeline.pipeline import run_pipeline

    families = run_pipeline(
        simplificada_path="tabelaprecozap.xls",
        detalhada_path="zap_Descritivos.xlsx",
        fornecedor="Zap Gráfica",
        output_dir="saida/",
    )
"""
from __future__ import annotations

import logging
from pathlib import Path

from .export.odoo_export import export_all
from .grouping.family import build_families
from .io.loaders import load_spreadsheet
from .matching.matcher import merge_supplier_sheets
from .models import ProductFamily
from .normalize.columns import normalize_columns
from .registry import SkuRegistry

logger = logging.getLogger(__name__)


def run_pipeline(
    simplificada_path: str | Path,
    detalhada_path: str | Path,
    *,
    fornecedor: str,
    output_dir: str | Path,
    sku_registry_path: str | Path = "sku_registry.json",
    simplificada_skiprows: int = 0,
) -> list[ProductFamily]:
    """
    `sku_registry_path` deve ser O MESMO arquivo entre execuções e entre
    segmentos (cartões, folheteria, blocados...) — é isso que garante SKU
    estável e evita duplicar produto no Odoo quando você reimportar uma
    planilha atualizada (ex.: só com preços novos). Ver registry.py.
    """
    registry = SkuRegistry(sku_registry_path)

    logger.info("Carregando planilha simplificada: %s", simplificada_path)
    df_simples = load_spreadsheet(simplificada_path, skiprows=simplificada_skiprows)
    df_simples = normalize_columns(df_simples)

    logger.info("Carregando planilha detalhada: %s", detalhada_path)
    df_detalhada = load_spreadsheet(detalhada_path)
    df_detalhada = normalize_columns(df_detalhada)
    # a coluna de descrição detalhada, no arquivo do site, normaliza para
    # 'descricao_detalhada' via config.COLUMN_ALIASES
    if "descricao_detalhada" not in df_detalhada.columns and "descricao_simples" in df_detalhada.columns:
        df_detalhada = df_detalhada.rename(columns={"descricao_simples": "descricao_detalhada"})

    logger.info("Cruzando planilhas pela coluna 'Código'...")
    df_merged = merge_supplier_sheets(df_simples, df_detalhada)

    logger.info("Agrupando em famílias de produto...")
    families = build_families(df_merged, fornecedor=fornecedor, registry=registry)
    logger.info(
        "%d linhas de fornecedor agrupadas em %d famílias de produto.",
        len(df_merged), len(families),
    )
    registry.save()
    logger.info("Registro de SKU salvo em %s", sku_registry_path)

    logger.info("Exportando CSVs de importação Odoo em %s", output_dir)
    paths = export_all(families, output_dir)
    for name, path in paths.items():
        logger.info("  -> %s: %s", name, path)

    return families
