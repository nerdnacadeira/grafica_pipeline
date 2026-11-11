# Contexto do projeto — para colar no início de uma conversa nova com o Claude

> Atualize este arquivo ao fim de cada etapa (e faça commit). Ele é a memória
> do projeto. Em conversa nova, anexe-o (ou cole) e diga: "Leia
> docs/CONTEXTO_PROJETO.md e README.md antes de qualquer coisa".

## 1. Quem e o quê
- **Missun**, dono do **Estúdio Refação** (gráfica/estúdio de design, Gama-DF).
  Desenvolvedor: Python, Docker, WordPress, Odoo.
- **Odoo 17 Community**, em Docker no Windows, com o módulo próprio
  `refacao_grafica` (campos `x_...`; **ainda não conferidos**, ver seção 6).
- Empresa nos registros: **Estúdio Refação**.
- Fornecedor terceirizado atual: **Zap Gráfica e Editora LTDA** (o nome no
  Odoo é exatamente esse; "Zap Gráfica" sozinho NÃO casa).

## 2. Regras de trabalho (erros que já aconteceram — não repetir)
1. **Nunca inventar campo, coluna ou nome técnico do Odoo.** Já inventei
   `x_fornecedor` e `is_subcontract`; causou erro de importação e perda de
   tempo. Conferir **no código-fonte do Odoo 17.0** antes de usar:
   `https://raw.githubusercontent.com/odoo/odoo/17.0/addons/<modulo>/...`
   (via curl/WebFetch). Se não der para conferir, dizer claramente que é
   hipótese.
2. **A versão é Odoo 17.** Não usar conhecimento de outras versões.
3. **Dizer o que foi testado e o que não foi.** Nada foi testado em Odoo real
   pelo Claude; quem testa é o Missun. Não afirmar "está certo" sem ter
   verificado.
4. **O Missun quer o resultado pronto, não tarefa de descoberta.** Explicações
   simples, passo a passo, documentação extensa (README) e comandos exatos.
5. **Pedir os arquivos que faltam** (ex.: código do módulo `refacao_grafica`)
   em vez de supor o conteúdo.
6. Nunca editar o `sku_registry.json` à mão. Ele é a memória dos SKUs.
7. Tratar o repositório como **privado**: tem preços de fornecedor.

## 3. Decisões de negócio já tomadas
- **A chave única é a coluna "Código"** da planilha (aceitar variações:
  Cod., CÓDIGO, Codigo). Zeros à esquerda não contam (`0001` = `1`).
- **1 produto por combinação real** (material, gramatura, acabamento, cor,
  tamanho), com N **faixas de quantidade** do fornecedor. Sem variantes Odoo.
- **Custo sempre UNITÁRIO** (preço do lote ÷ quantidade). O fornecedor só
  vende as quantidades que listou.
- **Importar só custo.** A margem fica nas listas de preço do Odoo, por
  categoria. Preço de venda unitário por quantidade já funciona na cotação.
- **SKU próprio** (`CART-0001`, `PANF-0012`...) + código do fornecedor sempre
  preservado nas linhas de fornecedor (aparece nos pedidos de compra).
- **Tipo "Serviço" + "Subcontratar serviço"** (gera compra automática ao
  confirmar a venda; só existe para Serviço e exige fornecedor no mesmo
  cadastro). Alternativa Produto + rotas não foi implementada.
- Reorganização/fusão de categorias: **descartada** (não mexer).
- Produtos próprios (apostilas etc.) vêm depois, fora deste pipeline.

## 4. O que está pronto (v1.1.0, validado pelo Missun em Odoo real)
- Pipeline Python (`executar.py` interativo; `python -m grafica_pipeline.cli`).
  Gera `1_produtos_e_fornecedor.csv` (importar em Produtos) e
  `2_lista_de_custo.csv` (importar em Listas de preços), mais
  `categorias_usadas.txt` e `avisos_codigos_duplicados.csv`.
- IDs externos em todas as linhas: reimportar **atualiza**, não duplica.
- Dois códigos para a mesma quantidade: os dois ficam no fornecedor; a lista
  de custo usa o menor.
- Segmentos já importados: **Cartões** (93 produtos) e **Folheteria**
  (234 produtos). 330 SKUs no registro.
- **Módulo Odoo `odoo_addons/refacao_custo_fornecedor`**: a coluna "Custo" da
  cotação (de `sale_margin`, que usa `standard_price`) passa a usar o preço do
  fornecedor para a quantidade da linha (`_select_seller`). Funcionando.
- Testes: `python -m pytest -q` (8 testes). Versionado em Git (tags v1.0.0,
  v1.1.0). Detalhes e passo a passo: `README.md`; histórico: `CHANGELOG.md`.

## 5. Fatos técnicos do Odoo 17 já verificados no código-fonte
- `product.template` **não** tem `item_ids`; regras de preço entram pela
  lista de preços (`product.pricelist.item`, `applied_on='1_product'`,
  `product_tmpl_id/id`, `min_quantity`, `compute_price`, `fixed_price`).
- Importador: linha só com colunas filhas continua o registro anterior;
  filho com ID externo atualiza; nunca apaga. `product.category` casa pelo
  caminho completo.
- Compra: `_select_seller` escolhe o **menor preço** entre as faixas com
  `min_qty <= quantidade`. `sale_margin`: Custo = `standard_price` (valor
  único, não varia com a quantidade) e margem = subtotal − custo × qtd.
- Precisão decimal de "Product Price" precisa de 4+ casas (custos como 0,137).

## 6. Pendências e próximos passos
- **Nova funcionalidade (próxima conversa): ajustes de preços.** Ideias
  ligadas a ela: lista de preços de **venda** derivada da lista de custo com
  margem por categoria; atualização só de custos quando o fornecedor mandar
  planilha nova; revisão das faixas de quantidade na venda.
- Conferir os campos `x_` do `refacao_grafica` (precisa do `product_template.py`
  do módulo). Marcação "Produto terceirizado" na aba Gráfica.
- Segmentos não tratados: banners/lonas/adesivos (área), blocos, brindes,
  encadernados. Cada um com regras próprias.
- Prefixo `CART-` repetido entre Cartões e Cartazes (mudar quebra SKUs).
- Custo abaixo da 1ª faixa na cotação usa o preço unitário da 1ª faixa (total
  menor que o real). Preço que sobe com a quantidade em dado do fornecedor
  (CART-0043 em 20000 un).
- Importação direta via XML-RPC, nomes de tamanho comercial (A4, F1...).

## 7. Como começar uma conversa nova
1. Anexe `docs/CONTEXTO_PROJETO.md`, `README.md` e `CHANGELOG.md`
   (ou o projeto inteiro, `.zip`).
2. Diga qual é a tarefa. Se for mexer no Odoo, anexe também os arquivos do
   módulo envolvido.
3. Crie uma branch: `git switch -c feature/<nome>`; ao terminar, atualize
   este arquivo, o CHANGELOG e a versão.
