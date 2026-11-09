"""
Testes de fumaça: rodam o pipeline inteiro nas planilhas de exemplo e conferem
os números e as regras que já foram validadas à mão.

Rodar:  python -m pytest -q
O registro de SKU usado é uma CÓPIA em pasta temporária; o real não é tocado.
"""
import csv
import shutil
from pathlib import Path

import pytest

from grafica_pipeline.pipeline import run_pipeline

RAIZ = Path(__file__).resolve().parent.parent
FORNECEDOR = "Zap Gráfica e Editora LTDA"

SEGMENTOS = {
    "cartoes": ("zap_cartoes/tabelaprecozap.xls", "zap_cartoes/zap_Descritivos.xlsx", 93, 434),
    "folheteria": (
        "zap_folheteria/tabelaprecozap_folheteria.xls",
        "zap_folheteria/zap_Descritivos_folheteria.xlsx",
        234,
        1152,
    ),
}


def _rodar(segmento, tmp_path, registro=None):
    simples, detalhada, _, _ = SEGMENTOS[segmento]
    tmp_path.mkdir(parents=True, exist_ok=True)
    if registro is None:
        registro = tmp_path / "sku_registry.json"
        shutil.copy(RAIZ / "sku_registry.json", registro)
    saida = tmp_path / segmento
    familias = run_pipeline(
        RAIZ / "dados_entrada" / simples,
        RAIZ / "dados_entrada" / detalhada,
        fornecedor=FORNECEDOR,
        output_dir=saida,
        sku_registry_path=registro,
    )
    return familias, saida, registro


def _ler(caminho):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("segmento", list(SEGMENTOS))
def test_contagens(segmento, tmp_path):
    _, _, produtos, linhas = SEGMENTOS[segmento]
    familias, saida, _ = _rodar(segmento, tmp_path)
    assert len(familias) == produtos
    arq1 = _ler(saida / "1_produtos_e_fornecedor.csv")
    assert len(arq1) == linhas
    assert sum(1 for r in arq1 if r["id"]) == produtos  # produto só na 1ª linha


@pytest.mark.parametrize("segmento", list(SEGMENTOS))
def test_skus_estaveis_e_sem_novos(segmento, tmp_path):
    """Com o registro real, nenhum SKU novo pode surgir (senão duplica no Odoo)."""
    _, _, _, _ = SEGMENTOS[segmento]
    antes = (RAIZ / "sku_registry.json").read_text(encoding="utf-8")
    _, _, registro = _rodar(segmento, tmp_path)
    assert registro.read_text(encoding="utf-8") == antes


def test_idempotente(tmp_path):
    _, saida1, reg = _rodar("cartoes", tmp_path / "a")
    _, saida2, _ = _rodar("cartoes", tmp_path / "b")
    for nome in ("1_produtos_e_fornecedor.csv", "2_lista_de_custo.csv"):
        assert (saida1 / nome).read_bytes() == (saida2 / nome).read_bytes()


def test_custo_e_unitario_e_ids_unicos(tmp_path):
    _, saida, _ = _rodar("cartoes", tmp_path)
    arq1 = _ler(saida / "1_produtos_e_fornecedor.csv")
    ids = [r["seller_ids/id"] for r in arq1]
    assert len(ids) == len(set(ids)) and all(ids)
    # custo UNITÁRIO: nenhuma faixa de cartão pode custar mais que R$ 5 por unidade
    assert max(float(r["seller_ids/price"]) for r in arq1) < 5
    # Quantidade maior quase sempre custa menos por unidade. Exceções existem
    # nos DADOS DO FORNECEDOR (ex.: CART-0043, 20000 un a 0,073 > 10000 un a
    # 0,0712); aqui só garantimos que são raras, para pegar divisão errada.
    atual, ultimo, subidas, passos = None, None, 0, 0
    for r in arq1:
        if r["id"]:
            atual, ultimo = r["id"], None
        preco = float(r["seller_ids/price"])
        if ultimo is not None:
            passos += 1
            subidas += preco > ultimo + 1e-9
        ultimo = preco
    assert subidas / passos < 0.02, f"{subidas} subidas em {passos} faixas"


def test_colunas_que_existem_no_odoo17(tmp_path):
    """Regressão: x_fornecedor e is_subcontract NÃO existem no Odoo 17."""
    _, saida, _ = _rodar("cartoes", tmp_path)
    cab = (saida / "1_produtos_e_fornecedor.csv").read_text(encoding="utf-8-sig").splitlines()[0]
    assert "x_fornecedor" not in cab and "is_subcontract" not in cab
    assert "service_to_purchase" in cab and "seller_ids/partner_id" in cab
    cab2 = (saida / "2_lista_de_custo.csv").read_text(encoding="utf-8-sig").splitlines()[0]
    assert "item_ids/product_tmpl_id/id" in cab2 and "item_ids/applied_on" in cab2


def test_codigo_com_zero_a_esquerda():
    import pandas as pd
    from grafica_pipeline.matching.matcher import _clean_key
    out = _clean_key(pd.Series(["0001", 1, "1.0", "AB01", "000"]))
    assert list(out[:3]) == ["1", "1", "1"]
    assert out[3] == "AB01" and out[4] == "0"
