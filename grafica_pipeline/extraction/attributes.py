"""
Extração de atributos estruturados a partir do texto de descrição do
fornecedor.

Categoria/subcategoria NÃO fica aqui — está em categorization.py, separado
de propósito, porque é a parte que você (Missun) mais vai editar. Este
arquivo cuida do resto: material, gramatura, acabamento, faces, cores,
dobras.
"""
from __future__ import annotations

import re

from ..models import ProductAttributes
from .categorization import resolve_subcategoria

# ---------------------------------------------------------------------------
# Dicionários de palavras-chave. Ficam de dados porque crescem com o tempo
# (novo fornecedor, novo tipo de acabamento) sem precisar tocar em lógica.
# ---------------------------------------------------------------------------

MATERIAL_KEYWORDS: dict[str, list[str]] = {
    "Couché": ["couché", "couche"],
    "Offset": ["offset"],
    "Kraft": ["kraft"],
    "Supremo": ["supremo"],
    "Apergaminhado": ["apergaminhado"],
    "Reciclato": ["reciclato"],
    "Metalizado": ["metalizado"],
    "Silver Lux": ["silver lux"],
    "Gold Master": ["gold master"],
    "Pero Plus": ["pero plus"],
    "PVC": ["pvc"],
    "Vinil": ["vinil"],
    "Lona": ["lona"],
    "Acrílico": ["acrílico", "acrilico"],
    "MDF": ["mdf"],
}

GRAMATURA_PATTERN = re.compile(r"(\d+)\s*g\b", re.IGNORECASE)

# Cada entrada: (regex do texto original, nome canônico do acabamento)
# Ordem importa: padrões mais específicos primeiro.
ACABAMENTO_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"lam(?:ina[cç][aã]o)?\s*fosca.*hot\s*stamping", re.I), "Laminação Fosca + Hotstamping"),
    (re.compile(r"lam(?:ina[cç][aã]o)?\s*fosca.*verniz\s*localizado", re.I), "Laminação Fosca + Verniz Localizado"),
    (re.compile(r"lam(?:ina[cç][aã]o)?\s*soft\s*touch", re.I), "Laminação Soft Touch"),
    (re.compile(r"lam(?:ina[cç][aã]o)?\s*fosca", re.I), "Laminação Fosca"),
    (re.compile(r"lam(?:ina[cç][aã]o)?\s*brilho", re.I), "Laminação Brilho"),
    (re.compile(r"lam(?:ina[cç][aã]o)?\s*hologr[aá]fica", re.I), "Laminação Holográfica"),
    (re.compile(r"hot\s*stamping", re.I), "Hotstamping"),
    (re.compile(r"verniz\s*uv\s*total", re.I), "Verniz UV Total"),
    (re.compile(r"verniz\s*localizado", re.I), "Verniz Localizado"),
    (re.compile(r"sem\s*verniz", re.I), "Sem Verniz"),
]

FACES_PATTERN = re.compile(r"frente\s*e\s*verso", re.I)
DOBRAS_PATTERN = re.compile(r"(\d+)\s*dobras?", re.IGNORECASE)

# Mapa Cores (ex.: "4X0") -> (faces de impressão, descrição de cor)
CORES_MAP: dict[str, tuple[str, str]] = {
    "1X0": ("Frente", "Preto e Branco"),
    "1X1": ("Frente e Verso", "Preto e Branco Frente e Verso"),
    "2X0": ("Frente", "Duotone"),
    "2X2": ("Frente e Verso", "Duotone Frente e Verso"),
    "4X0": ("Frente", "Colorido"),
    "4X1": ("Frente e Verso", "Colorido Frente e Verso Preto e Branco"),
    "4X4": ("Frente e Verso", "Colorido Frente e Verso"),
}


def extract_material(descricao: str) -> str | None:
    lowered = descricao.lower()
    for canonical, keywords in MATERIAL_KEYWORDS.items():
        for kw in keywords:
            if re.search(rf"\b{re.escape(kw)}\b", lowered):
                return canonical
    return None


def extract_gramatura(descricao: str) -> str | None:
    match = GRAMATURA_PATTERN.search(descricao)
    return f"{match.group(1)}g" if match else None


def extract_acabamento(descricao: str) -> str | None:
    for pattern, canonical in ACABAMENTO_PATTERNS:
        if pattern.search(descricao):
            return canonical
    return None


def extract_faces_acabamento(descricao: str) -> str | None:
    if FACES_PATTERN.search(descricao):
        return "Frente e Verso"
    if extract_acabamento(descricao) not in (None, "Sem Verniz"):
        return "Frente"
    return None


def extract_faces_e_cor_impressao(cores_code: str) -> tuple[str | None, str | None]:
    """A partir do código de cores (ex.: '4X0'), devolve (faces, descrição)."""
    key = str(cores_code).strip().upper()
    return CORES_MAP.get(key, (None, None))


def extract_dobras(descricao: str) -> str | None:
    match = DOBRAS_PATTERN.search(descricao)
    return f"{match.group(1)} dobras" if match else None


def extract_all(descricao: str, cores_code: str, categoria_original: str, tam: str = "") -> ProductAttributes:
    """Executa todas as extrações de uma vez para uma linha de produto."""
    faces_impressao, cores_impressao = extract_faces_e_cor_impressao(cores_code)
    return ProductAttributes(
        material=extract_material(descricao),
        gramatura=extract_gramatura(descricao),
        acabamento=extract_acabamento(descricao),
        faces_acabamento=extract_faces_acabamento(descricao),
        faces_impressao=faces_impressao,
        cores_impressao=cores_impressao,
        dobras=extract_dobras(descricao),
        subcategoria=resolve_subcategoria(descricao, categoria_original, tam),
    )
