# grafica_pipeline — importação de produtos terceirizados no Odoo 17

**Estúdio Refação** · versão **1.0.0** (04/11/2026) · ver `CHANGELOG.md`

Este projeto pega as duas planilhas que o fornecedor entrega (a de preços e a
descrição detalhada copiada do site) e devolve **arquivos prontos para
importar no Odoo 17**: produtos, fornecedor, código do fornecedor, custo por
faixa de quantidade e lista de preços de custo.

Roda por fora do Odoo. Você roda no seu computador, confere, e importa pela
tela de importação normal do Odoo.

---

## 1. Resumo do que ele faz

- **Lê qualquer formato de planilha.** O `.xls` do fornecedor na verdade é uma
  página de internet disfarçada; o programa descobre o formato real pelo
  conteúdo do arquivo, não pela extensão.
- **Cruza as duas planilhas pela coluna "Código"** (aceita "Cod.", "CÓDIGO",
  "Codigo"...). Códigos numéricos com zero à esquerda (`0001` × `1`) são
  tratados como o mesmo código.
- **Cria 1 produto por combinação real** de material + gramatura + acabamento
  + cor + tamanho, com as faixas de quantidade que o fornecedor realmente
  vende para aquela combinação (50, 100, 250... ou só 500, 1000, 3000...).
- **Dá um SKU seu a cada produto** (`CART-0001`, `PANF-0012`...). O código
  original do fornecedor **nunca se perde**: fica em cada faixa de quantidade.
- **Importa só custo.** Nenhuma margem é calculada aqui. A margem continua nas
  suas listas de preço por categoria, no Odoo.

---

## 2. Instalação (uma vez só)

1. Ter o **Python 3.10 ou mais novo** instalado.
2. Abrir o terminal **dentro da pasta do projeto** (a pasta onde está o
   `executar.py`) e rodar:

```
pip install -r requirements.txt
```

---

## 3. Pastas do projeto

```
grafica_pipeline/
├── executar.py              ⭐ RODE ESTE (ele pergunta tudo)
├── requirements.txt         lista do que instalar
├── CHANGELOG.md             histórico de versões
├── tests/                   testes automáticos (python -m pytest)
├── .gitignore               o que o Git ignora (ex.: saida/)
├── sku_registry.json        ⚠️ MEMÓRIA DOS SKUs — nunca apague nem troque
├── README.md                este arquivo
├── dados_entrada/           suas planilhas, uma subpasta por segmento
│   ├── zap_cartoes/
│   └── zap_folheteria/
├── saida/                   os arquivos gerados (criada ao rodar)
└── grafica_pipeline/        o código (você só edita 2 arquivos, ver seção 11)
```

> **Sobre o `sku_registry.json`:** ele guarda qual combinação de produto já
> recebeu qual SKU. É isso que impede que uma planilha nova **duplique**
> produtos no Odoo. Ele já vem com os SKUs dos produtos que você importou.
> Faça backup dele junto com o resto. Se for apagado, os SKUs são recalculados
> do zero e podem sair diferentes dos que já estão no Odoo.

---

## 4. Como rodar

### 4.1 Modo simples (recomendado)

```
python executar.py
```

(No Windows, se `python` não funcionar, use `py executar.py`.)

Ele pergunta, nesta ordem:

1. **Pasta com as duas planilhas** do fornecedor, ex.: `dados_entrada\zap_folheteria`
   (pode colar o caminho com ou sem aspas).
2. **Qual arquivo é a planilha simplificada** (a que tem preço e quantidade) e
   **qual é a detalhada** (descrição completa do site). Ele sempre pergunta e
   nunca tenta adivinhar, porque já adivinhou errado uma vez.
3. **Nome do fornecedor.** Tem que ser **idêntico** ao contato cadastrado no
   Odoo: `Zap Gráfica e Editora LTDA`.
4. **Pasta de saída**, ex.: `saida\folheteria`.
5. **Arquivo de registro de SKU.** Aperte Enter para usar o padrão (o
   `sku_registry.json` da pasta do projeto).

### 4.2 Modo avançado (um comando só)

Útil para repetir sem responder perguntas. Rode da pasta do projeto:

```
python -m grafica_pipeline.cli --simplificada dados_entrada/zap_folheteria/tabelaprecozap_folheteria.xls --detalhada dados_entrada/zap_folheteria/zap_Descritivos_folheteria.xlsx --fornecedor "Zap Gráfica e Editora LTDA" --output saida/folheteria -v
```

### 4.3 Regras para não ter problema

- Rode **um segmento por vez**, cada um com sua pasta de saída
  (`saida/cartoes`, `saida/folheteria`, e assim por diante).
- Use **sempre o mesmo `sku_registry.json`** em todos os segmentos.
- Escreva o nome do fornecedor **sempre igual** em todas as execuções.

---

## 5. O que é gerado (em `saida/<segmento>/`)

| Arquivo | Para que serve |
|---|---|
| **`1_produtos_e_fornecedor.csv`** | Produtos **e** o cadastro do fornecedor (código dele, quantidade mínima, custo, prazo), tudo num arquivo só. Importar em **Produtos**. |
| **`2_lista_de_custo.csv`** | A lista de preços **"Custo - Zap Gráfica e Editora LTDA"** com o custo de cada faixa. Importar em **Listas de preços**. |
| `categorias_usadas.txt` | Lista das categorias que o arquivo 1 usa. Todas precisam existir no Odoo. |
| `avisos_codigos_duplicados.csv` | **Só aparece se necessário.** Casos em que o fornecedor tem 2 códigos para a mesma especificação e quantidade (ver seção 10). |
| `opcional/atributos_extras.csv` | Campos extras (material, gramatura, acabamento...). **Só importe se esses campos existirem no módulo `refacao_grafica`.** Pode ignorar. |

**Por que são só dois arquivos principais:** o Odoo importa um tipo de cadastro
por arquivo, mas aceita as linhas "filhas" dentro do mesmo arquivo. Por isso o
fornecedor entra junto com o produto (aparece como linhas extras logo abaixo
de cada produto). A lista de preços de custo precisa de arquivo à parte
porque, no Odoo 17, a tela de produtos não aceita regras de lista de preços.

**Como ler o arquivo 1:** cada produto ocupa uma linha com todos os dados e,
logo abaixo, uma linha por faixa de quantidade adicional, só com os dados do
fornecedor. Não apague essas linhas em branco e não ordene o arquivo.

---

## 6. Antes de importar (checklist, 5 minutos)

1. **Fornecedor cadastrado** com o nome exatamente igual ao que você digitou
   no passo 3 da seção 4.1, **ativo** (não arquivado) e não restrito a outra
   empresa.
2. **Categorias existem.** Abra o `categorias_usadas.txt`. O Odoo localiza a
   categoria pelo **nome completo** (o caminho que aparece no produto, ex.:
   `All / Gráfica / Cartões`). Se as suas ficam dentro de uma categoria-pai,
   escreva esse caminho em `ODOO_CATEGORY_PREFIX`, no arquivo
   `grafica_pipeline/config.py`, e rode de novo.
3. **Unidade de medida** chamada `Unidades` existe (o nome fica em
   `ODOO_THIRD_PARTY_DEFAULTS["uom"]`, no mesmo `config.py`).
4. **Casas decimais dos preços com 4 ou mais.** Os custos têm 4 casas
   (ex.: `0,1370` por cartão). Com 2 casas o Odoo arredonda para `0,14`.
   Veja em Configurações → Técnico → Estrutura do banco de dados →
   Precisão decimal → **Product Price** (precisa do modo desenvolvedor).
5. **Faça backup do banco** antes da primeira importação grande.

---

## 7. Passo a passo no Odoo

> **Teste primeiro com 3 produtos.** Abra o arquivo 1, copie o cabeçalho + as
> linhas dos 3 primeiros produtos (cada um com suas linhas de fornecedor
> logo abaixo) para um arquivo novo e importe esse. Se estiver certo,
> importe o arquivo completo.

### 7.1 Importar os produtos e o fornecedor

1. Vá na **lista de Produtos** (Vendas ou Compras → Produtos).
2. Abra a opção **Importar registros** (fica no menu de ações ⚙ ou em
   Favoritos, no topo da lista, conforme a sua tela).
3. Carregue o `1_produtos_e_fornecedor.csv`.
4. **Confira o mapeamento:** as colunas devem aparecer todas reconhecidas
   sozinhas, inclusive as que começam com `seller_ids/` (o fornecedor). Se
   **só 1 coluna** foi reconhecida, você abriu a importação na tela errada.
   Volte e abra pela lista de Produtos.
5. Clique em **Testar**. Se não der erro, clique em **Importar**.

### 7.2 Importar a lista de custo

1. Vá em **Listas de preços** (Vendas → Produtos → Listas de preços).
2. **Importar registros** → carregue o `2_lista_de_custo.csv`.
3. Mapeamento reconhecido sozinho → **Testar** → **Importar**.

Isso cria a lista **"Custo - Zap Gráfica e Editora LTDA"**. Não precisa criar
antes.

> **Importe nesta ordem:** primeiro o 1, depois o 2. As regras da lista de
> custo apontam para os produtos, que precisam já existir.

### 7.3 Conferir

- Abra um produto: ele deve estar como **Serviço**, com **"Subcontratar
  serviço"** marcado e, na aba de compras, uma linha de fornecedor por faixa
  de quantidade, cada uma com o **código do fornecedor**.
- Abra a lista "Custo - ...": uma regra por produto e faixa.
- Faça uma **cotação de teste** de 100 unidades, confirme a venda e veja se o
  Odoo gerou o pedido de compra para o fornecedor, com o código da faixa certa.

### 7.4 Ligar suas listas de margem ao custo

Nas suas listas de preço de venda (as de margem por categoria), cada regra
deve **calcular sobre outra lista de preços**, escolhendo "Custo - Zap
Gráfica e Editora LTDA". Assim o Odoo pega o custo certo da faixa de
quantidade antes de aplicar a sua margem.

Uma conta que pode ajudar: se a sua margem é **sobre o preço de venda**, o
percentual da regra (desconto negativo = acréscimo) é:

| Margem desejada | Acréscimo sobre o custo |
|---|---|
| 20% | 25,00% |
| 30% | 42,86% |
| 40% | 66,67% |

É só um exemplo de conta. Teste com uma cotação antes de confiar.

---

## 8. Atualizar preços (o fornecedor mandou planilha nova)

Não existe um modo "só preço". Faça o mesmo de sempre:

1. Coloque as planilhas novas na pasta do segmento.
2. Rode `python executar.py` (mesmo fornecedor, mesmo registro de SKU).
3. Importe de novo o arquivo 1 e o arquivo 2.

Como cada produto e cada faixa têm um código interno fixo, **o Odoo atualiza o
que já existe e cria só o que é novo**. Nada duplica.

**Uma limitação:** se o fornecedor **parar de vender** uma faixa, a linha
antiga **continua** no Odoo. A importação cria e atualiza, mas não apaga.
Apague essa linha manualmente.

---

## 9. Se aparecer erro

| Mensagem | O que significa | O que fazer |
|---|---|---|
| "Defina o fornecedor do qual deseja comprar este serviço automaticamente" | O produto foi marcado "Subcontratar serviço" sem fornecedor. | Importe o **arquivo 1 inteiro** (o fornecedor vai junto). Não use arquivos de versões antigas. |
| "No matching record found for name '...'" no campo **Vendor/Fornecedor** | O nome do fornecedor não bate com nenhum contato. | Copie o nome exato do contato no Odoo e rode de novo. Veja se o contato não está arquivado. |
| "No matching record found for name '...'" no campo **Product Category/Categoria** | A categoria não existe com esse nome. | Crie a categoria ou ajuste `ODOO_CATEGORY_PREFIX` (seção 6, item 2). |
| "Product that is not a service can not create RFQ." | O produto não está como Serviço. | Mantenha o tipo **Serviço** (ver seção 12). |
| Só 1 coluna reconhecida no mapeamento | Importação aberta no cadastro errado. | Arquivo 1 pela lista de **Produtos**, arquivo 2 pela lista de **Listas de preços**. |
| Custo aparece `0,14` em vez de `0,137` | Poucas casas decimais no preço. | Seção 6, item 4. |

---

## 10. Avisos que o programa mostra ao rodar

- **"linha(s) de cabeçalho repetido removida(s)"** — normal. O fornecedor
  repete o cabeçalho da tabela a cada categoria.
- **"código(s) da planilha simplificada sem correspondência..."** — se a lista
  só tiver nomes de categoria em maiúsculas (ex.: `FILIPETAS`, `PÔSTER`), é
  normal: são títulos de seção. Se aparecer **código de produto de verdade**,
  esse produto ficará só com a descrição curta. Confira as planilhas.
- **"código(s) duplicado(s) na planilha detalhada: CÓDIGO"** — normal. É o
  cabeçalho repetido dentro da planilha do site.
- **"N quantidade(s) com 2+ códigos do fornecedor"** — o fornecedor tem dois
  códigos para a mesma especificação e quantidade, com preços diferentes
  (exemplo real: `6102` a R$ 138,50 e `6102A` a R$ 134,99). O programa mantém
  **os dois** no cadastro de fornecedor (nenhum código se perde). O Odoo, ao
  comprar, escolhe o **menor preço**, e a lista de custo segue a mesma regra.
  O `avisos_codigos_duplicados.csv` lista cada caso para você conferir se é o
  que você quer.

---

## 11. Onde editar categorias e subcategorias

Tudo em **`grafica_pipeline/extraction/categorization.py`**. São duas listas,
na ordem em que o sistema as consulta:

1. **`SUBCATEGORY_KEYWORDS`**: palavra no texto da descrição → subcategoria.
   Cada linha é `"Nome da Subcategoria": ["palavra1", "palavra2"]`. A ordem
   importa: a primeira linha que bater vence.
2. **`SIZE_RULES`**: se nenhuma palavra bateu, decide pelo **tamanho**. Cada
   regra é `SizeRule("Nome", largura_mm, altura_mm, tolerancia_mm)`. Vale
   para o papel em pé ou deitado. Já vem uma regra: ~100×200 mm vira Filipeta.
3. Se nada bateu, mantém a categoria original da planilha do fornecedor.

> Ao mudar essas regras, produtos **que já têm SKU mantêm o SKU**, mas o
> **nome da categoria** no arquivo muda. Reimportar atualiza a categoria
> do produto no Odoo.

Outros pontos que você pode editar:

- `config.py` → `ODOO_THIRD_PARTY_DEFAULTS` (empresa, tipo, unidade) e
  `ODOO_CATEGORY_PREFIX`.
- `extraction/attributes.py` → materiais, acabamentos e cores reconhecidos.

---

## 12. Decisões importantes e o porquê

- **Produto tipo "Serviço", não "Produto".** No Odoo 17, a opção "Subcontratar
  serviço" (que gera a compra automática ao confirmar a venda) **só existe
  para o tipo Serviço**. Foi verificado no código-fonte do Odoo. O Odoo
  também exige que o fornecedor já esteja cadastrado no produto, e por isso
  tudo vai no mesmo arquivo. Se você preferir tipo Produto, existe outro
  caminho (rotas "Comprar" + "Sob encomenda"), que não está implementado.
- **1 produto por combinação real, sem variantes do Odoo.** Variantes
  gerariam combinações que o fornecedor não vende.
- **SKU próprio com registro permanente.** O mesmo produto sempre recebe o
  mesmo SKU. Por isso reimportar atualiza em vez de duplicar.
- **Só custo.** A margem é decisão sua e fica nas listas de preço do Odoo.
- **Cada linha de fornecedor e cada regra de preço tem um ID interno fixo**
  (`seller_<SKU>_<código>` e `custo_<SKU>_<código>`). Sem isso, reimportar
  duplicaria as linhas.

---

## 13. Referência técnica: campos conferidos no código do Odoo 17

Todos os campos usados nos arquivos foram conferidos no código-fonte do
Odoo 17.0 (`addons/product`, `addons/sale_purchase`, `addons/base_import`):

| Campo | Modelo | Observação |
|---|---|---|
| `detailed_type` = `service` | produto | `type` é calculado a partir dele |
| `service_to_purchase` | produto | "Subcontratar serviço"; exige tipo Serviço **e** fornecedor no mesmo cadastro |
| `seller_ids/partner_id, product_code, product_name, min_qty, price, delay` | fornecedor do produto | 1 linha por faixa |
| `item_ids/applied_on` = `1_product` | regra de lista de preços | sem isso a regra vale para todos os produtos |
| `item_ids/compute_price` = `fixed`, `fixed_price`, `min_quantity` | regra de lista de preços | custo unitário por faixa |
| `item_ids` na lista, e **não** no produto | — | `product.template` não tem `item_ids` no Odoo 17 |

Regras de importação do Odoo que o projeto usa: linha só com colunas "filhas"
entra no registro da linha de cima; linha filha com ID existente é
atualizada, sem ID existente é criada; nunca apaga.

---

## 14. Pendências e ideias registradas

- **Campos do módulo `refacao_grafica`** (`x_material`, `x_gramatura`...): o
  arquivo `opcional/atributos_extras.csv` assume nomes que ainda **não foram
  conferidos** no módulo. Quando você mandar o `product_template.py` do
  módulo, eu ajusto e incluo no arquivo principal.
- **Marcação "Produto terceirizado" na aba Gráfica** do módulo: não
  implementada.
- **Prefixo de SKU:** Cartões de Visita e Cartazes usam o prefixo `CART-`. O
  número nunca repete, mas o prefixo confunde. Mudar quebraria SKUs já
  importados; só mexer com planejamento.
- **Subcategoria pela descrição:** nas planilhas atuais a descrição não diz o
  tipo do produto (só papel, gramatura, acabamento, cor). Por isso, quase
  sempre vale a categoria original do fornecedor. A regra por tamanho cobre
  parte do problema.
- **Segmentos ainda não tratados:** produtos por área (banners, lonas,
  adesivos), blocos (talões, comandas), brindes, encadernados (agendas,
  planners). Cada um terá regras próprias.
- **Busca por atributo na cotação:** usar Atributos que não geram variante
  (não Etiquetas).
- **Nomes de tamanho comercial** (A4, A5; F1, F2, F4...).
- **Importação direta pelo Odoo (XML-RPC)**, sem passar por CSV.
- **Preço que sobe com a quantidade** (dado do fornecedor, ex.: CART-0043 em
  20000 un): a lista de custo usa a faixa mais alta, enquanto o fornecedor do
  produto usa o menor preço. Impacto pequeno; tratar se incomodar.
- **Margem por quantidade no Odoo:** conferir o comportamento da lista
  "Custo" quando a quantidade vendida fica entre duas faixas (o Odoo usa a
  faixa mínima imediatamente abaixo).

---

## 15. Histórico

**04/11/2026 — v1.0.0**
- Versionado no Git, com testes automáticos, `.gitignore` e `CHANGELOG.md`.
- Importação real validada no Odoo 17.

**02/11/2026**
- Produtos + fornecedor + "Subcontratar serviço" num **único arquivo**; lista
  de custo em outro. Antes eram 4 arquivos.
- Removidas colunas que **não existem** no Odoo 17 (`x_fornecedor`,
  `is_subcontract`). Era a causa do erro de "definir o fornecedor".
- Corrigido o cabeçalho que ligava as regras de preço aos produtos
  (`product_tmpl_id/id`) e incluído `applied_on`.
- **Corrigido risco de duplicação:** linhas de fornecedor e regras de preço
  agora têm ID interno. Nas versões anteriores, reimportar duplicaria essas
  linhas (os produtos em si já eram atualizados).
- Corrigido o cruzamento de códigos com **zero à esquerda** (`0001` × `1`).
  Efeito: os produtos `PANF-0049`, `PANF-0053` e `PANF-0057` deixam de
  existir; as faixas deles agora estão nos produtos corretos. **Se você os
  importou antes, arquive esses 3 no Odoo.**
- Lista de custo usa o menor custo quando há 2 códigos para a mesma
  quantidade; novo `avisos_codigos_duplicados.csv`.
- Registro de SKU fixo na pasta do projeto (não depende de onde você roda).
- Novo `categorias_usadas.txt` e `requirements.txt`.

---

## 16. Versionamento e uso em vários computadores (Git/GitHub)

### 16.1 Publicar pela primeira vez
1. No GitHub, crie um repositório **privado** (as planilhas têm preços do
   fornecedor e o registro tem seus SKUs). Não marque README nem .gitignore.
2. Na pasta do projeto:

```
git remote add origin https://github.com/SEU_USUARIO/grafica_pipeline.git
git push -u origin main --tags
```

### 16.2 Usar em outro computador
```
git clone https://github.com/SEU_USUARIO/grafica_pipeline.git
cd grafica_pipeline
python -m venv .venv
.venv\Scripts\activate          (Windows)   |   source .venv/bin/activate  (Linux/Mac)
pip install -r requirements.txt
python -m pytest -q               (opcional: confirma que tudo funciona)
python executar.py
```

### 16.3 Rotina de todo dia
- **Antes** de rodar: `git pull` (traz o `sku_registry.json` mais novo).
- **Depois** de rodar e importar: `git add sku_registry.json dados_entrada`,
  `git commit -m "Importação <segmento> <data>"`, `git push`.
- ⚠️ O `sku_registry.json` é a memória dos SKUs. **Sempre `pull` antes e `push`
  depois**; rodar em dois computadores sem sincronizar cria SKUs diferentes
  para o mesmo produto. Se der conflito no Git nesse arquivo, não escolha um
  lado às cegas: peça ajuda.
- Não versione a pasta `saida/` (já está no `.gitignore`): ela se refaz.

### 16.4 Numeração de versões
`MAJOR.MINOR.PATCH`. Ao mudar algo: anote em `CHANGELOG.md`, atualize
`__version__` em `grafica_pipeline/__init__.py` e crie a etiqueta:
`git tag -a v1.1.0 -m "descrição"` e `git push --tags`.

---
