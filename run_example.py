import logging

from grafica_pipeline.pipeline import run_pipeline

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

families = run_pipeline(
    simplificada_path="/mnt/user-data/uploads/tabelaprecozap.xls",
    detalhada_path="/mnt/user-data/uploads/zap_Descritivos.xlsx",
    fornecedor="Zap Gráfica",
    output_dir="/home/claude/grafica_pipeline/saida",
)

print()
print(f"Total de famílias de produto geradas: {len(families)}")
print()
print("Exemplo de família (a primeira):")
f = families[0]
print(f"  Nome base : {f.descricao_base}")
print(f"  Categoria : {f.categoria} / {f.attributes.subcategoria}")
print(f"  Material  : {f.attributes.material} {f.attributes.gramatura}")
print(f"  Acabamento: {f.attributes.acabamento}")
print(f"  Faixas de quantidade:")
print(f"  SKU próprio: {f.internal_sku}")
print(f"  Códigos originais do fornecedor (nunca perdidos): {f.codigos_fornecedor_todos}")
for tier in f.sorted_tiers():
    print(f"    - {tier.min_qty:>6} un | custo unit R$ {tier.custo_unitario:.4f} "
          f"| código fornecedor: {tier.codigo_fornecedor}")
