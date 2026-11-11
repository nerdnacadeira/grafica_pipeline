# Futuras Implementações e Funcionalidades do Pipeline Odoo (qui 05 nov 2026 01:25:58)
'''
Leia esse arquivo e veja o que podemos executar numa ordem de complexidade. Classifique e crie um plano de ação para implementar essas ideias gradualmente sem quebrar nosso projeto. Sempre usando o versionamento como orientado na memória e na skill
'''

## Políticas de controle
Marcar a política de controle de Faturas do Fornecedor em 'em Quantidades Solicitadas'


## Editar categorias e subcategorias

2. **`SIZE_RULES`**: se nenhuma palavra bateu, decide pelo **tamanho**. Cada regra é `SizeRule("Nome", largura_mm, altura_mm, tolerancia_mm)`. Vale para o papel em pé ou deitado. Já vem uma regra: ~100×200 mm vira Filipeta. 

Esse item consta no README e eu gostaria de poder especificar uma categoria original para aplicar essa regra e gerar outras categorias. Por exemplo: 
    - ~100×200 mm vira Filipeta somente em 'PANFLETOS, FLYERS E FOLHETOS'
    - ~100x150 mm vira Panfleto somente em 'PANFLETOS, FLYERS E FOLHETOS'



## Local seguro para 'sku_registry.json'
'''
- Definir um local seguro para que não aconteça nenhuma duplicação do arquivo. Sugiro a raiz de instalação do Odoo mas, se houver outro local pra mantê-lo seguro, aceito sugestões.
- Manter um backup desse arquivo em alguma outra pasta, caso as próximas versões prejudiquem a correspondência entre os produtos.

Isso é uma boa ideia? Tem alguma sugestão melhor? O gitignore pode ajudar nisso sem precisar mudar o local do arquivo 'sku_registry.json'?
'''

## Módulo Pipeline
Será que conseguimos criar um módulo com esse pipeline? Se sim, olha só o que pensei:
- campos para definir os locais dos arquivos
- botões para executar os códigos e gerar as planilhas
- atalhos diretos para os locais onde importar os produtos, listas, etc

## Financeiro e Contabilidade
Eu não tenho grana pra comprar módulos 'Premium' do Odoo. Portanto, vamos ter que achar alguma forma de criar nosso próprio departamento de custos, receitas, despesas, lucros, etc. Tudo isso usando o que temos gratuitamente, nos inspirando nos módulos pagos (sem ferir os direitos de uso, lógico).

Sendo assim, o que eu gostaria de ter na minha instalação:
- demonstrativos de gastos, custos, lucro, etc... por períodos assim como já existem na sessão 'Painéis';

### Departamentos e Centros de custos
Será que conseguimos organizar minhas impressoras como centros de custos que utilize meus gastos com tintas e outros insumos?
Poderia ser algo em que eu possa incluir novas impressoras e incluir os insumos de cada uma para que eu tenha um controle do que elas gastam e o que me dão de lucro.
Possibilidade de poder saber e também prever se elas se pagam, se me dão lucro. Quem sabe até calcular e criar metas de vendas para uma nova impressora de outro modelo, onde eu insira os custos dos insumos, os produtos que ela pode produzir e ter uma noção de quanto eu preciso vender pra adquirir novos equipamentos.


