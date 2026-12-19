# fornecedor-raio-x

Dossiê público de um fornecedor a partir de um CNPJ, cruzando bases
abertas brasileiras — cadastro, contratos públicos e sanções publicadas —
com fonte e data em cada seção e **sem juízo de valor**: a ferramenta não
diz que uma empresa é "limpa" nem "corrupta"; ela mostra os registros
públicos como publicados, para um humano decidir.

> **English summary:** A public supplier dossier tool for Brazil. Given a
> CNPJ (company tax ID), it crosses open government data — supplier
> registry (Compras.gov.br), company registry (Receita Federal open data),
> public contracts (PNCP) and published sanctions (CEIS/CNEP, CGU) — and
> renders a dated Markdown/JSON dossier with source attribution. No
> verdicts: absence of a record is not a certificate, and every sanction
> is shown with its exact scope and validity period. Legal entities only,
> no personal data.

## O contexto: dados públicos fragmentados e o GovHub

Quem quer saber com quem o governo contrata precisa visitar meia dúzia de
sistemas que não conversam entre si: o cadastro de fornecedores mora no
Compras.gov.br, os contratos são publicados no PNCP, as sanções ficam no
Portal da Transparência, a situação cadastral está na Receita Federal.
Cada base tem sua interface, seu formato e seu ritmo de atualização. A
informação é pública, mas está fragmentada — e dado fragmentado é dado
que quase ninguém cruza.

É esse o problema que o **GovHub** enfrenta dentro do governo: plataforma
livre do Ipea com a Universidade de Brasília que integra e qualifica
dados dos sistemas estruturantes federais (ComprasGov, Siafi,
TransfereGov, Siape) com arquitetura Medallion — bronze, prata, ouro — e
**cruzamento declarado por chaves conformadas**, como o CNPJ. Publicamente,
o GovHub é código aberto (MIT), método e catálogo; os dados que ele
qualifica dentro dos órgãos são institucionais.

Este repositório aplica o mesmo método do lado de fora, só com o que
qualquer cidadão pode acessar: as bases abertas equivalentes, cruzadas
pela chave conformada CNPJ. É due diligence de prateleira para quem
contrata, pesquisa ou fiscaliza — reproduzível por qualquer pessoa, sem
credencial funcional e sem base secreta.

## O que a ferramenta faz

Dado um CNPJ, monta um dossiê datado com quatro seções:

1. **Cadastro como fornecedor federal** — Compras.gov.br Dados Abertos:
   razão social, CNAE, natureza jurídica, porte, município/UF, situação
   de habilitação.
2. **Cadastro da empresa** — dados abertos de CNPJ da Receita Federal:
   situação cadastral, data de início de atividade, CNAE principal.
3. **Contratos públicos** — PNCP: contratos no recorte de anos pedido,
   com órgão contratante, objeto, valor global publicado e vigência,
   mais agregados por órgão.
4. **Sanções publicadas** — CEIS e CNEP do Portal da Transparência, com
   tipo, órgão sancionador, **abrangência e vigência exatas**.

Saída em Markdown (para ler e compartilhar) ou JSON (para processar).
Cada seção declara fonte, URL e data da consulta. Fonte indisponível ou
sem credencial vira seção **"não consultado"** — nunca é disfarçada de
ausência de registro.

## Glossário curto

- **PNCP** — Portal Nacional de Contratações Públicas, criado pela Lei
  nº 14.133/2021: onde União, estados e municípios publicam editais,
  atas e contratos. Tem API pública de consulta, sem chave.
- **CEIS** — Cadastro Nacional de Empresas Inidôneas e Suspensas:
  sanções que impedem contratar com o poder público, cada uma com
  abrangência e prazo próprios.
- **CNEP** — Cadastro Nacional de Empresas Punidas: punições da Lei
  Anticorrupção (Lei nº 12.846/2013).
- **UASG** — Unidade Administrativa de Serviços Gerais: a unidade
  compradora dentro de um órgão federal, identificada por código no
  Compras.gov.br.
- **Chave conformada** — o identificador comum que permite cruzar bases
  diferentes; aqui, o CNPJ normalizado de 14 dígitos.

## Exemplo narrado

Com o CNPJ público do Banco do Brasil (`00.000.000/0001-91`), em modo
exemplo gravado (sem rede):

```bash
PYTHONPATH=src python -m fornecedor_raio_x dossie 00.000.000/0001-91 --exemplo
```

O relatório abre declarando o que é — retrato de registros públicos, sem
juízo — e mostra o cadastro de fornecedor (razão social, CNAE de bancos
múltiplos, sociedade de economia mista, Brasília/DF), a situação
cadastral ativa na Receita, a seção de contratos no formato do PNCP
(no exemplo gravado, um contrato sintético rotulado como tal) e a seção
de sanções como **não consultada**, porque o exemplo roda sem a chave do
Portal da Transparência. Essa última parte é proposital: a ferramenta
prefere declarar a lacuna a sugerir que não há sanções.

Ao vivo, sem `--exemplo`, cadastro e contratos são consultados nas APIs
públicas na hora (com cache local); sanções exigem a chave gratuita do
cidadão em `PORTAL_TRANSPARENCIA_API_KEY` ou um CSV de download em massa
via `--sancoes-csv`.

## Como rodar

Requer Python 3.10+, sem dependências.

```bash
pip install -e .
fornecedor-raio-x dossie 00.000.000/0001-91
fornecedor-raio-x dossie 00000000000191 --anos 2024,2025,2026 --formato json
fornecedor-raio-x dossie 00000000000191 --exemplo          # sem rede
fornecedor-raio-x dossie 00000000000191 --sancoes-csv ceis.csv
```

## Testes

```bash
python -m unittest discover -s tests -v
```

Os testes rodam sem rede, sobre respostas gravadas e sintéticas: validação
de CNPJ, ausência de linguagem de veredito, descarte de campos de pessoa
física, vigência de sanção e agregados de contratos.

## Estrutura

```
src/fornecedor_raio_x/
  cnpj.py        # chave conformada: normalização e dígitos verificadores
  connectors.py  # conectores das bases públicas, cache, coleta educada
  dossier.py     # cruzamento e montagem do dossiê
  report.py      # relatório Markdown
  cli.py         # CLI (dossie)
examples/        # respostas gravadas para rodar sem rede
docs/            # mapa de fontes e método
tests/           # testes sem rede
```

## Limites declarados

- **Sem veredito.** Nada aqui afirma que uma empresa é idônea ou não.
  Ausência de registro não é atestado; presença de sanção não é
  condenação genérica — sanção tem órgão, abrangência e vigência, e é
  assim que ela aparece.
- **Dado público pode estar desatualizado ou errado na fonte.** O dossiê
  é um retrato datado; o registro original manda. Valores de contrato
  são os globais publicados, sem aditivos posteriores nem execução.
- **Recorte declarado.** Contratos são os do PNCP nos anos pedidos; a
  API pública é lenta e oscila, e falhas de coleta aparecem no relatório
  como recorte incompleto. Contratos anteriores ao PNCP ou fora dele não
  aparecem.
- **Só pessoa jurídica.** Sócios, contatos e qualquer dado de pessoa
  física são descartados na origem, mesmo quando a base os publica.
- **Fontes com chave são declaradas.** Sanções ao vivo exigem a chave
  gratuita do Portal da Transparência; sem ela, a seção sai como "não
  consultado", nunca como "sem sanções".

## Licença

MIT. Dados das bases públicas são de livre utilização com crédito à
fonte (Lei de Acesso à Informação; Decreto nº 8.777/2016).
