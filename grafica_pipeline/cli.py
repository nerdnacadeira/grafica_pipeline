"""
Interface de linha de comando do pipeline. Pensada para uso sem precisar
editar nenhum arquivo Python — só chamar pelo terminal com os caminhos dos
arquivos.

Exemplo (rodando da pasta raiz do projeto):

    python -m grafica_pipeline.cli \
        --simplificada dados_entrada/zap_folheteria/tabelaprecozap_folheteria.xls \
        --detalhada dados_entrada/zap_folheteria/zap_Descritivos_folheteria.xlsx \
        --fornecedor "Zap Gráfica e Editora LTDA" \
        --output saida/folheteria

O registro de SKU (sku_registry.json) fica por padrão na raiz do projeto
e é compartilhado entre todas as execuções — não precisa (nem deve) ser
apagado ou trocado entre segmentos.
"""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Converte planilhas de fornecedor em CSVs de importação para o Odoo."
    )
    parser.add_argument("--simplificada", required=True, help="Planilha simplificada do fornecedor")
    parser.add_argument("--detalhada", required=True, help="Planilha detalhada (copiada do site)")
    parser.add_argument("--fornecedor", required=True, help="Nome do fornecedor (IDÊNTICO ao contato no Odoo)")
    parser.add_argument("--output", required=True, help="Pasta de saída dos CSVs (ex.: saida/folheteria)")
    parser.add_argument(
        "--registry", default=str(Path(__file__).resolve().parent.parent / "sku_registry.json"),
        help="Caminho do registro de SKU (padrão: sku_registry.json na pasta do projeto). "
             "Use O MESMO arquivo em todas as execuções/segmentos.",
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s: %(message)s",
    )

    families = run_pipeline(
        simplificada_path=args.simplificada,
        detalhada_path=args.detalhada,
        fornecedor=args.fornecedor,
        output_dir=args.output,
        sku_registry_path=args.registry,
    )
    print(f"OK: {len(families)} produtos gerados em {args.output}")


if __name__ == "__main__":
    main()
