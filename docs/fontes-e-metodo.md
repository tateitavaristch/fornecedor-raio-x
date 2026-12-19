# Fontes e método

## O método GovHub em miniatura

O GovHub (Ipea + UnB) integra dados dos sistemas estruturantes do governo
federal com arquitetura Medallion (bronze → prata → ouro) e **cruzamento
declarado por chaves conformadas**. Este projeto reproduz o método em
escala de uma ferramenta:

- **Bronze:** respostas cruas das APIs públicas, guardadas no cache local
  com a URL de origem.
- **Prata:** registros normalizados, cruzados pela chave conformada
  **CNPJ** (14 dígitos, verificadores conferidos), com campos de pessoa
  física descartados na origem.
- **Ouro:** o dossiê — Markdown ou JSON, cada seção com fonte e data.

Publicamente, o GovHub é código (MIT), método e catálogo; os dados vêm
das bases abertas equivalentes abaixo, acessíveis a qualquer cidadão
(Lei de Acesso à Informação e Decreto nº 8.777/2016). Nenhum acesso
institucional é usado.

## Mapa de fontes

| Seção do dossiê | Fonte | Acesso | Observações |
|---|---|---|---|
| Cadastro como fornecedor | Compras.gov.br Dados Abertos, `/modulo-fornecedor/1_consultarFornecedor` | API pública, sem chave | Exige `ativo=true`; traz sócios e contatos, que são descartados |
| Cadastro da empresa | Receita Federal, dados abertos de CNPJ, via BrasilAPI | API pública, sem chave | Só campos da pessoa jurídica; QSA descartado |
| Contratos | PNCP, API pública de consulta `/api/consulta/v1/contratos` | API pública, sem chave | Lenta e oscilante; paginada; filtro local por `niFornecedor`; modo `--snapshot` para arquivo já coletado |
| Sanções CEIS/CNEP | Portal da Transparência (CGU) | API com chave gratuita do cidadão ou CSV de download em massa | Sem chave/CSV, a seção sai como "não consultado" |

## Regras de leitura

1. **Sem veredito.** O dossiê não diz "empresa limpa" nem "empresa
   corrupta". Ele mostra registros públicos datados.
2. **Ausência não é atestado.** Não achar contrato no recorte ou sanção
   no cadastro significa apenas isso: não foi achado ali, naquela data.
3. **Sanção tem escopo.** Órgão sancionador, abrangência e vigência são
   exibidos como publicados. Sanção encerrada aparece como encerrada.
4. **Só pessoa jurídica.** CNPJ, órgão e agregados. Sócios, contatos e
   qualquer dado de pessoa física ficam fora, mesmo quando publicados.
5. **Coleta educada.** Cache local, teto de páginas, User-Agent
   identificado, nenhum contorno de bloqueio.
