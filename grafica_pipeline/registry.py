"""
Registro persistente de SKU: garante que a MESMA combinação de produto
sempre receba o MESMO SKU interno, não importa em que ordem ela apareça na
planilha do fornecedor, nem em quantas vezes o pipeline for executado.

Por que isso existe: a importação do Odoo reconhece "é o mesmo produto de
antes" pelo identificador externo (nossa coluna `id` = `product_<SKU>`).
Se o SKU mudasse de execução pra execução (ex.: por ter sido calculado só
pela posição na planilha), reimportar seria interpretado como produto novo
— duplicando em vez de atualizar. Este registro fica salvo em disco
(JSON) e é consultado/atualizado a cada execução, funcionando como a
"memória" de qual combinação já tem qual código.

Um único arquivo de registro pode (e deve) ser compartilhado entre todos
os segmentos (cartões, folheteria, blocados, etc.) para garantir que não
existam dois produtos diferentes com o mesmo SKU.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path


class SkuRegistry:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._family_key_to_sku: dict[str, str] = {}
        self._counters: dict[str, int] = defaultdict(int)
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._family_key_to_sku = data.get("family_key_to_sku", {})
            self._counters = defaultdict(int, data.get("counters", {}))

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(
                {
                    "family_key_to_sku": self._family_key_to_sku,
                    "counters": dict(self._counters),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    def get_or_create(self, family_key: str, prefix: str) -> str:
        """
        Devolve o SKU já existente para essa combinação de produto, ou
        cria um novo (próximo número disponível para o prefixo) se for a
        primeira vez que essa combinação aparece.
        """
        if family_key in self._family_key_to_sku:
            return self._family_key_to_sku[family_key]

        self._counters[prefix] += 1
        sku = f"{prefix}-{self._counters[prefix]:04d}"
        self._family_key_to_sku[family_key] = sku
        return sku
