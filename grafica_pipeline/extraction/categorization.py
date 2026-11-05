"""
TUDO relacionado a categoria e subcategoria de produto mora neste arquivo.
A ideia é que você (Missun) consiga adicionar ou ajustar uma regra aqui
sem precisar entender o resto do código — só editando as DUAS listas
abaixo (SUBCATEGORY_KEYWORDS e SIZE_RULES).

Como o sistema decide a subcategoria de um produto, em ordem:

  1. Palavra-chave no texto da descrição (SUBCATEGORY_KEYWORDS) — se a
     descrição contém uma palavra ligada a uma subcategoria, usa ela.
     Isso é decidido primeiro porque é o sinal mais confiável (o texto
     "disse" o que é).

  2. Se nenhuma palavra bateu, tenta por TAMANHO (SIZE_RULES) — útil
     pros casos em que a descrição não menciona nem "panfleto" nem
     "filipeta", mas o tamanho do papel já entrega qual é (o caso que
     você descreveu: ~100x200mm que às vezes é vendido como Filipeta,
     mesmo a categoria da planilha dizendo Panfleto).

  3. Se nem palavra nem tamanho bateram, mantém a categoria original
     que veio na planilha do fornecedor (nunca fica em branco).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# =============================================================================
# 1) REGRAS POR PALAVRA-CHAVE
# =============================================================================
# Formato: "Nome da Subcategoria": ["palavra 1", "palavra 2", ...]
#
# - As palavras são procuradas dentro da descrição do produto, sem diferenciar
#   maiúscula/minúscula e sem precisar de acento certo (ex.: "cartao" também
#   encontra "cartão").
# - A ORDEM das linhas importa: se duas subcategorias tiverem palavras que
#   podem aparecer na mesma descrição, a que estiver escrita PRIMEIRO nesta
#   lista tem prioridade. É por isso que "Filipeta" está antes de "Panfleto"
#   — se a descrição disser as duas palavras (raro, mas por segurança),
#   Filipeta vence.
# - Para adicionar uma subcategoria nova: adicione uma linha nova em
#   qualquer lugar da lista, com o nome que você quer que apareça no Odoo e
#   as palavras que a identificam.
# - Para corrigir uma subcategoria que está classificando errado: procure a
#   linha dela e ajuste as palavras.
# =============================================================================
SUBCATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Cartão de Visita": ["cartão de visita", "cartao de visita"],
    "Cartão de Vacina": ["cartão de vacina"],
    "Cartão Fidelidade": ["cartão fidelidade"],
    "Cartão Duplo": ["cartão duplo"],
    "Filipeta": ["filipeta"],
    "Mini Panfleto": ["mini panfleto"],
    "Panfleto": ["panfleto", "flyer", "folheto"],
    "Folder": ["folder"],
    "Adesivo": ["adesivo"],
    "Etiqueta": ["etiqueta"],
    "Banner": ["banner", "x banner"],
    "Faixa": ["faixa"],
    "Cartaz": ["cartaz"],
    "Pôster": ["pôster", "poster"],
    "Envelope": ["envelope"],
    "Convite": ["convite"],
    "Bloco": ["bloco", "comanda", "receituário", "talão"],
    "Apostila": ["apostila"],
    "Caderno": ["caderno"],
    "Agenda": ["agenda"],
    "Calendário": ["calendário", "folhinha"],
    "Crachá": ["crachá", "crachás", "credencial"],
    "Cardápio": ["cardápio"],
    "Catálogo": ["catálogo"],
    "Papel Timbrado": ["papel timbrado"],
    "Pasta": ["pasta"],
    "Placa": ["placa"],
    "Embalagem": ["embalagem", "caixa", "saco"],
    "Sacola": ["sacola"],
    "Certificado": ["certificado"],
    "Revista": ["revista"],
    "Carnê": ["carnê"],
    "Carimbo": ["carimbo"],
    "Ficha": ["ficha"],
    "Ingresso": ["ingresso"],
    "Tags": ["tag"],
}


@dataclass
class SizeRule:
    """Uma regra de desambiguação por tamanho."""
    subcategoria: str
    largura_mm: float
    altura_mm: float
    tolerancia_mm: float = 5.0  # margem de erro aceita (corte varia um pouco)


# =============================================================================
# 2) REGRAS POR TAMANHO (só usadas quando NENHUMA palavra-chave bateu acima)
# =============================================================================
# Formato: SizeRule("Nome da Subcategoria", largura_mm, altura_mm, tolerancia_mm)
#
# - largura_mm / altura_mm: o tamanho "alvo" que identifica essa subcategoria.
#   Não precisa saber se veio como "100x200" ou "200x100" na planilha — o
#   sistema testa nos dois sentidos automaticamente.
# - tolerancia_mm: quantos milímetros de diferença ainda contam como "é essa
#   subcategoria". Ex.: com tolerância 10, um tamanho de 98x203 ainda bate
#   com a regra de 100x200.
# - Se dois tamanhos-alvo forem muito próximos e um produto puder bater com
#   os dois, a regra que estiver PRIMEIRO na lista abaixo vence — mesma
#   lógica de prioridade da lista de palavras-chave.
# - Para adicionar uma regra nova: copie uma linha, troque o nome e as
#   medidas.
# =============================================================================
SIZE_RULES: list[SizeRule] = [
    # Exemplo mencionado pelo Missun: ~100x200mm que é vendido como Filipeta
    # mesmo quando a descrição não usa essa palavra.
    SizeRule("Filipeta", 100, 200, tolerancia_mm=10),
]


_SIZE_PATTERN = re.compile(r"(\d+(?:[.,]\d+)?)\s*[xX×]\s*(\d+(?:[.,]\d+)?)")


def parse_tam_mm(tam: str) -> tuple[float, float] | None:
    """Extrai (largura_mm, altura_mm) de um texto de tamanho tipo
    '91 x 51', '100x200mm', '91X51'. Devolve None se não conseguir ler."""
    if not tam:
        return None
    match = _SIZE_PATTERN.search(str(tam))
    if not match:
        return None
    a = float(match.group(1).replace(",", "."))
    b = float(match.group(2).replace(",", "."))
    return (a, b)


def _size_matches(tam_mm: tuple[float, float], rule: SizeRule) -> bool:
    a, b = tam_mm
    alvo_a, alvo_b = rule.largura_mm, rule.altura_mm
    tol = rule.tolerancia_mm
    # testa nos dois sentidos (91x51 é o mesmo papel que 51x91)
    direto = abs(a - alvo_a) <= tol and abs(b - alvo_b) <= tol
    invertido = abs(a - alvo_b) <= tol and abs(b - alvo_a) <= tol
    return direto or invertido


def resolve_subcategoria(descricao: str, categoria_original: str, tam: str = "") -> str:
    """
    Decide a subcategoria final de um produto, na ordem descrita no topo
    deste arquivo: palavra-chave -> tamanho -> categoria original.
    """
    lowered = (descricao or "").lower()

    # 1) por palavra-chave
    for subcategoria, keywords in SUBCATEGORY_KEYWORDS.items():
        for kw in keywords:
            if re.search(rf"\b{re.escape(kw)}\b", lowered):
                return subcategoria

    # 2) por tamanho
    tam_mm = parse_tam_mm(tam)
    if tam_mm is not None:
        for rule in SIZE_RULES:
            if _size_matches(tam_mm, rule):
                return rule.subcategoria

    # 3) fallback: mantém o que veio do fornecedor
    return categoria_original
