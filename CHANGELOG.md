# Changelog

Formato: [Versionamento Semântico](https://semver.org/lang/pt-BR/).
MAJOR = muda o formato dos arquivos de importação; MINOR = recurso novo;
PATCH = correção.

## [1.0.0] — 2026-11-04
Primeira versão versionada (já testada em importação real no Odoo 17).

### Funcionalidades
- Detecção do formato real da planilha (XLSX, XLS, HTML disfarçado de XLS, CSV).
- Cruzamento das planilhas simplificada + detalhada pela coluna "Código",
  com variações de nome e zeros à esquerda (`0001` = `1`).
- 1 produto por combinação real (material, gramatura, acabamento, cor, tamanho)
  com N faixas de quantidade; custo sempre **unitário**.
- SKU próprio estável (`sku_registry.json`); código do fornecedor preservado.
- 2 arquivos de importação: `1_produtos_e_fornecedor.csv` e `2_lista_de_custo.csv`,
  com IDs externos em todas as linhas (reimportar atualiza, não duplica).
- "Subcontratar serviço" (compra automática na venda), empresa Estúdio Refação.
- `categorias_usadas.txt` e `avisos_codigos_duplicados.csv`.
- `executar.py` interativo e `python -m grafica_pipeline.cli`.
- Testes automáticos (`python -m pytest`).

### Corrigido durante o desenvolvimento
- Removidas colunas inexistentes no Odoo 17 (`x_fornecedor`, `is_subcontract`).
- `product_tmpl_id/id` e `applied_on` nas regras da lista de custo.
- Linhas de fornecedor/regras sem ID (duplicavam ao reimportar).
- Zeros à esquerda no cruzamento (PANF-0049/0053/0057 deixaram de existir).
- Registro de SKU ancorado na pasta do projeto.

### Conhecido
- Dados do fornecedor com preço que sobe com a quantidade (ex.: CART-0043,
  20000 un a 0,073 > 10000 un a 0,0712). Fiel à planilha, não é erro do código.
