"""
Jeito mais simples de rodar o pipeline: sem decorar comando nenhum, o
programa PERGUNTA o que precisa.

Como usar:
    python executar.py

E responder as perguntas que aparecem no terminal.
"""
from __future__ import annotations

import sys
from pathlib import Path

from grafica_pipeline.pipeline import run_pipeline

PLANILHA_EXTENSOES = (".xls", ".xlsx", ".csv")
# O registro de SKU fica SEMPRE na pasta do projeto, não importa de onde você rode.
REGISTRO_PADRAO = Path(__file__).resolve().parent / "sku_registry.json"


def _perguntar(mensagem: str, padrao: str = "") -> str:
    sufixo = f" [{padrao}]" if padrao else ""
    resposta = input(f"{mensagem}{sufixo}: ").strip().strip('"')
    return resposta or padrao


def _listar_planilhas(pasta: Path) -> list[Path]:
    return sorted(
        p for p in pasta.iterdir()
        if p.is_file() and p.suffix.lower() in PLANILHA_EXTENSOES
    )


def _escolher_arquivo(planilhas: list[Path], papel: str) -> Path:
    print(f"\nQual desses arquivos é a planilha {papel}?")
    for i, p in enumerate(planilhas, start=1):
        print(f"  {i}) {p.name}")
    while True:
        escolha = input(f"Digite o número (1-{len(planilhas)}): ").strip()
        if escolha.isdigit() and 1 <= int(escolha) <= len(planilhas):
            return planilhas[int(escolha) - 1]
        print("Número inválido, tenta de novo.")


def main() -> None:
    print("=== Pipeline de importação de produtos (Estúdio Refação) ===\n")

    pasta_entrada = Path(_perguntar("Pasta com as duas planilhas do fornecedor"))
    if not pasta_entrada.is_dir():
        print(f"ERRO: pasta '{pasta_entrada}' não existe.")
        sys.exit(1)

    planilhas = _listar_planilhas(pasta_entrada)
    if len(planilhas) < 2:
        print(f"ERRO: encontrei só {len(planilhas)} planilha(s) em '{pasta_entrada}'. "
              f"Preciso de pelo menos 2 (simplificada + detalhada).")
        sys.exit(1)

    # Sempre pergunta, mesmo com só 2 arquivos — tentei um dia adivinhar
    # pelo tamanho do arquivo e adivinhei errado (o .xls do fornecedor é
    # texto HTML puro, que pesa mais que um .xlsx comprimido, mesmo tendo
    # menos informação útil). Melhor perguntar sempre do que arriscar
    # inverter as colunas de preço e descrição sem avisar.
    simplificada = _escolher_arquivo(planilhas, "SIMPLIFICADA (com preço e quantidade)")
    detalhada = _escolher_arquivo(planilhas, "DETALHADA (descrição completa, copiada do site)")

    fornecedor = _perguntar("Nome do fornecedor, IDÊNTICO ao contato no Odoo (ex.: Zap Gráfica e Editora LTDA)")
    while not fornecedor:
        print("O nome do fornecedor não pode ficar em branco.")
        fornecedor = _perguntar("Nome do fornecedor, IDÊNTICO ao contato no Odoo (ex.: Zap Gráfica e Editora LTDA)")

    pasta_saida = Path(_perguntar("Pasta de saída (onde salvar os CSVs prontos)", "saida"))

    registro = Path(_perguntar(
        "Arquivo de registro de SKU (use SEMPRE o mesmo entre execuções)",
        str(REGISTRO_PADRAO),
    ))

    print(f"\nProcessando...")
    print(f"  Simplificada: {simplificada}")
    print(f"  Detalhada:    {detalhada}")
    print(f"  Fornecedor:   {fornecedor}")
    print(f"  Saída:        {pasta_saida}")
    print(f"  Registro SKU: {registro}\n")

    families = run_pipeline(
        simplificada_path=simplificada,
        detalhada_path=detalhada,
        fornecedor=fornecedor,
        output_dir=pasta_saida,
        sku_registry_path=registro,
    )

    print(f"\nPronto! {len(families)} produtos gerados em '{pasta_saida}'.")
    print("Arquivos gerados:")
    print("  1_produtos_e_fornecedor.csv  -> importar em PRODUTOS (primeiro)")
    print("  2_lista_de_custo.csv         -> importar em LISTAS DE PREÇOS (depois)")
    print("  categorias_usadas.txt        -> categorias que precisam existir no Odoo")
    print("Veja o README.md, seção 'Passo a passo no Odoo'.")


if __name__ == "__main__":
    main()
