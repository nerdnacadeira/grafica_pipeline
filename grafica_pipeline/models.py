"""
Modelos de dados do pipeline.

Um SourceRow é uma linha já normalizada e casada (simplificada + detalhada).
Várias SourceRow que representam a MESMA especificação de produto em
quantidades diferentes (ex.: 50, 100, 250 cartões do mesmo papel/acabamento)
são agrupadas em uma ProductFamily — que é o que efetivamente vira 1 produto
no Odoo, com N faixas de preço (QuantityTier).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SourceRow:
    """Uma linha crua, já com colunas normalizadas, de uma variante+quantidade."""

    codigo: str
    categoria: str
    descricao: str          # descrição mais detalhada disponível (site > planilha simples)
    cores: str               # ex.: "4X0", "1X1"
    qtde: int
    tam: str                 # ex.: "91x51"
    prazo: float | None
    preco_total: float       # preço do LOTE inteiro (ex.: R$ 64,30 pelos 50 cartões)
    fornecedor: str = ""

    @property
    def preco_unitario(self) -> float:
        if self.qtde <= 0:
            return 0.0
        return round(self.preco_total / self.qtde, 4)


@dataclass
class ProductAttributes:
    """Atributos extraídos da descrição, usados para nome, categoria e tags."""

    material: str | None = None
    gramatura: str | None = None       # ex.: "300g"
    acabamento: str | None = None       # ex.: "Laminação Fosca"
    faces_acabamento: str | None = None  # "Frente" | "Frente e Verso"
    faces_impressao: str | None = None   # derivado de Cores: "Frente" | "Frente e Verso"
    cores_impressao: str | None = None   # derivado de Cores: "Colorido" | "Preto e Branco" ...
    dobras: str | None = None            # ex.: "2 dobras" — diferencia Folder de Panfleto
    subcategoria: str | None = None


@dataclass
class QuantityTier:
    """
    Uma faixa de quantidade dentro de uma família de produto.

    Só carrega CUSTO. O preço de venda é decisão de negócio e fica 100% no
    Odoo (listas de preço por categoria, já usadas hoje) — este pipeline
    nunca calcula margem, de propósito.
    """

    min_qty: int
    custo_unitario: float          # preço de CUSTO por unidade (fornecedor)
    codigo_fornecedor: str          # SKU exato do fornecedor para essa faixa (nunca descartado)
    prazo: float | None = None


@dataclass
class ProductFamily:
    """
    Um produto único no Odoo: uma combinação fixa de
    material + gramatura + acabamento + cores + tamanho,
    vendida em múltiplas faixas de quantidade.
    """

    family_key: str                 # chave interna de agrupamento
    categoria: str
    descricao_base: str             # descrição "canônica" da família (sem qtde)
    tam: str
    attributes: ProductAttributes
    tiers: list[QuantityTier] = field(default_factory=list)
    fornecedor: str = ""
    internal_sku: str = ""          # SKU PRÓPRIO (Estúdio Refação), nunca um código do fornecedor

    def add_tier(self, tier: QuantityTier) -> None:
        self.tiers.append(tier)

    def sorted_tiers(self) -> list[QuantityTier]:
        return sorted(self.tiers, key=lambda t: t.min_qty)

    @property
    def default_code(self) -> str:
        """Código interno do produto no Odoo. Deve ser o SKU PRÓPRIO, nunca
        emprestado do fornecedor — o código do fornecedor fica preservado
        por faixa em supplierinfo, nunca perdido."""
        return self.internal_sku or self.family_key

    @property
    def codigos_fornecedor_todos(self) -> str:
        """Todos os códigos originais do fornecedor desta família, para
        rastreabilidade total mesmo fora do supplierinfo.csv."""
        return ", ".join(t.codigo_fornecedor for t in self.sorted_tiers())
