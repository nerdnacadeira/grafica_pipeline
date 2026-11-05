"""
Configuração central do pipeline de tratamento de dados de fornecedores
para importação no Odoo 17 (Estúdio Refação).

Qualquer coisa que mude entre fornecedores (nomes de coluna, empresa,
formato de arquivo) deve ser parametrizável aqui, nunca hardcoded
dentro da lógica de negócio.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Empresa (Odoo `res.company`) usada em todos os produtos importados
# ---------------------------------------------------------------------------
COMPANY_NAME = "Estúdio Refação"

# ---------------------------------------------------------------------------
# Apelidos aceitos para cada coluna lógica.
# O normalizador de colunas (normalize/columns.py) tenta casar, em ordem,
# qualquer uma dessas variações (case-insensitive, sem acento) com a coluna
# lógica correspondente. Isso cobre fornecedores diferentes que nomeiam a
# mesma coisa de formas diferentes.
# ---------------------------------------------------------------------------
COLUMN_ALIASES: dict[str, list[str]] = {
    "codigo": ["codigo", "código", "cod.", "cod", "sku", "referencia", "ref"],
    "categoria": ["categoria", "categoria_produto", "category"],
    "descricao_simples": [
        "descricao do servico", "descrição do serviço", "descricao", "desc",
    ],
    "descricao_detalhada": [
        "descricao", "descrição", "descricao do site", "descrição do site",
    ],
    "cores": ["cores", "cor", "impressao", "impressão"],
    "peso": ["peso", "peso g", "peso total"],
    "qtde": ["qtde", "quantidade", "qtd", "qty"],
    "tam": ["tam", "tamanho", "dimensoes", "dimensões", "medida"],
    "prazo": ["prazo", "prazo dias", "prazo de producao", "prazo de produção"],
    "preco": [
        "preco r$", "preço r$", "preco", "preço", "preco final", "preço final",
    ],
}

# Nome lógico da coluna-chave usada para cruzar as duas planilhas do
# fornecedor (simplificada x detalhada). Ver memória do projeto: é sempre
# a coluna "Código", mas o NOME da coluna varia por fornecedor.
MATCH_KEY = "codigo"

# ---------------------------------------------------------------------------
# Regras fixas para produtos terceirizados no Odoo, conforme levantado com
# o Missun (ver memória de projeto). Usadas pelo exportador Odoo.
# ---------------------------------------------------------------------------
ODOO_THIRD_PARTY_DEFAULTS = {
    # No Odoo 17 a opção "Subcontratar serviço" (campo service_to_purchase,
    # que gera cotação de compra automática ao confirmar a venda) SÓ existe
    # para produtos do tipo Serviço. Verificado no código-fonte do Odoo 17
    # (addons/sale_purchase). Por isso o tipo aqui é "service".
    "detailed_type": "service",
    "company_id": COMPANY_NAME,
    "purchase_ok": True,
    "sale_ok": True,
    "invoice_policy": "order",
    # Nome da unidade de medida como aparece no SEU Odoo (idioma português).
    "uom": "Unidades",
}

# Prefixo colocado na frente do nome da categoria no arquivo 1.
# O Odoo localiza a categoria pelo NOME COMPLETO (o caminho que aparece no
# campo Categoria do produto). Se suas categorias estão soltas na raiz,
# deixe vazio. Se estão dentro de outra, ex.: "All / Gráfica / ", escreva o
# caminho aqui, terminando em " / ".
ODOO_CATEGORY_PREFIX = ""

# Nota de decisão de produto: este pipeline NUNCA calcula preço de venda.
# Margem é decisão de negócio e fica 100% nas listas de preço do Odoo
# (por categoria, já em uso). Ver export/odoo_export.py para como a lista
# de CUSTO gerada aqui se conecta às listas de margem existentes.