# 4. Da extração histórica ao modelo reutilizável

*16/12/2026. Os arquivos estão em [`extracoes/`](extracoes/) e [`modelos/`](modelos/); as
verificações, em [`evidencias/verificacao/`](evidencias/verificacao/).*

## Dois artefatos

| | Extração histórica | Arquivo-modelo |
|---|---|---|
| Onde | `extracoes/edital-NNN-AAAA.json` | `modelos/<modelo>.json` |
| O que é | O edital como ele é: datas vencidas, erros de digitação, número e ano | A mesma configuração, pronta para ser ponto de partida |
| Contrato | `gps.edital.configuracao/1` | o mesmo |
| Quem produz | A skill oficial do GPS, executada por um leitor, e conferida por outro | `scripts/transformar.py`, sobre a extração |
| Serve para | Conferir o modelo contra a fonte; auditar | Importar num Edital novo, em qualquer instalação |

Os dois validam contra o esquema oficial e são aceitos pelo leitor e pelo tradutor do produto
(`scripts/validar_arquivo.py` usa `leitura.ler` e `traducao.traduzir`, e não um esquema à parte).

## A extração

**Fonte.** O contrato tem uma fonte só, e no portal o cronograma e as fichas de pontuação são PDFs
separados do edital. `scripts/preparar_fonte.py` une o edital e os anexos necessários num PDF,
na ordem do portal, e grava um manifesto com o endereço e o resumo SHA-256 de cada parte. O resumo
do PDF unido é o `fonte.sha256` da extração.

**Skill.** Cada extração seguiu o `NUCLEO.md`, o `esquema.json` e o `ambiguidades.md` do pacote que
o GPS oferece para baixar (`backend/processo_seletivo/editais/importacao/recursos/`), sem instrução
nova. O roteiro comum só fixou o que é desta execução: a fonte, a saída e a validação obrigatória.

**Verificação independente.** Cada extração foi conferida, contra o PDF, por um leitor que não a
escreveu e que não podia alterá-la: só relatar. Cada relatório tem de 66 a 106 conferências item a
item (todas as vagas, todas as datas, todas as linhas de barema e amostras do resto).

| Edital | Parecer | Conferências | Divergências | Invenção de valor |
|---|---|---|---|---|
| 14/2026 | fiel | 96 | 1 | nenhuma |
| 47/2025 | fiel | 66 | 4 | nenhuma |
| 114/2026 | fiel | 106 | 2 | nenhuma |
| 28/2026 | fiel com ressalvas | 94 | 4 | nenhuma |
| 58/2026 | fiel com ressalvas | 95 | 3 | nenhuma |
| 69/2026 | fiel com ressalvas | 81 | 4 | nenhuma |
| 89/2026 | fiel com ressalvas | 102 | 3 | nenhuma |
| 154/2025 | fiel com ressalvas | 80 | 5 | nenhuma |

Nenhuma divergência foi de valor numérico: são página de origem, classificação de pendência e
julgamento sobre o que o edital deixa em aberto. As que eram correção de fato foram aplicadas por
`scripts/corrigir_extracoes.py`, que grava o que mudou em
[`correcoes-aplicadas.json`](evidencias/verificacao/correcoes-aplicadas.json) — 18 correções, em
três editais. A maior é de critério: a entrevista de verificação da autodeclaração passou a ser
Etapa também no 89 e no 114, como já era no 28 e no 154.

**O que as extrações registram como pendência.** 138 pendências nos oito arquivos: 53 fora do
escopo do contrato (classificação, sorteio, desempate, convocação, recursos, comissões), 48
ambiguidades do edital, 24 divergências do próprio edital e 13 itens não representáveis.

**Ausente não virou valor.** Dos 127 instantes do cronograma, 117 vêm sem hora no edital, e ficam
`ausente`. O cadastro de reserva, o caráter de Etapa e a data de norma que o edital não escreve
ficam `ausente` ou `incerto`.

## A regra de passagem

`scripts/transformar.py` faz oito coisas, e só elas:

1. **Identificação neutra.** Número e ano ficam `ausente`; o título é o nome do modelo.
2. **Calendário de referência.** Todas as datas andam o mesmo número inteiro de semanas, múltiplo de
   52, até o cronograma cair depois de 01/02/2027. Os dias da semana e os intervalos se conservam.
3. **Datas que a fonte errou** são corrigidas quando a receita as nomeia (duas, no 28/2026: ano de
   2025 num cronograma de 2026). A extração continua guardando o erro.
4. **Eventos que não importariam** saem (um, no 28/2026: o início das aulas, com duas datas em duas
   versões do anexo).
5. **Caráter de Etapa que o GPS não publica** é ajustado quando a receita o nomeia (um, no 14/2026:
   a Prova de Títulos "eliminatória" sem nota mínima — ver [`06-lacunas-do-gps.md`](06-lacunas-do-gps.md)).
6. **Títulos de capítulo do original** ("5. DA INSCRIÇÃO", sozinhos na linha) saem do texto das
   seções: o GPS imprime o título de cada seção.
7. **Pendências da edição** (divergências de data e de identificação) saem; entra uma que diz o que
   o arquivo é.
8. **Proveniência.** `fonte` continua apontando o PDF de origem; cada objeto conserva página e
   trecho; `extensoes.biblioteca_de_modelos` registra o modelo, a versão, a extração de origem com o
   resumo dela e cada regra aplicada.

**O que a passagem não faz**, de propósito: não renomeia Perfil, não troca vaga, não reescreve
seção, não decide hora. O modelo é a configuração de um edital de verdade, e é o GPS que lista o que
é da oferta de origem. Trocar "Polo Iúna" por "Polo A" e o texto por marcadores pareceria mais
genérico e seria menos verdadeiro: cada troca é uma decisão que ninguém tomou, e a biblioteca da
`188` foi desenhada para modelos que são Editais reais, com a revisão à vista (D-001, D-007).

## O que a importação não traz, e como entrou no modelo nativo

A importação oficial entrega Perfis, Modalidades, quadro, cronograma, Etapas, barema, documentos,
seções, teto de inscrições e validade. Fica fora dela, por decisão da `183`, tudo o que decide quem
é selecionado: marco classificatório, sorteio, corte, desempate, forma de convocação, reversão,
sequência de convocação e efeitos das Etapas restritas.

Uma limitação do importador não é uma limitação do domínio: tudo isso se compõe na etapa
Classificação. Para o Edital-base de cada modelo, `scripts/composicao.py` faz essa composição pela
mesma gravação de rascunho da tela, a partir das pendências "fora do escopo" que a extração
registrou. Cada decisão está no catálogo, com a cláusula que a sustenta e a natureza dela:

| Natureza | O que é | Quantas, nos oito modelos |
|---|---|---|
| do edital | O edital escreve a regra; a decisão só a traduz | 22 |
| interpretação | O edital sustenta a decisão, mas não a escreve com estas palavras | 37 |
| exigência do GPS | O GPS pede um valor que nenhum edital do Cefor declara (hora, fonte do sorteio) | 11 |

O **arquivo-modelo não leva a Classificação**: o contrato não a tem. Quem o importa numa instalação
sem a biblioteca recebe as pendências "fora do escopo" e a compõe; a ficha do modelo, no catálogo,
diz o que escolher e por quê.

## As respostas às decisões da conferência

A importação pede à pessoa o que o edital não decide. Nos oito modelos foram 180 respostas, todas
do catálogo: 117 horas (o dia inteiro), 36 cadastros de reserva, 14 vezes "é eliminatória?" e 13
vezes "é classificatória?". Ficaram fora da importação, com o motivo dito pelo GPS, 24 documentos
com condição e 12 Regras Normativas sem percentual declarado.
