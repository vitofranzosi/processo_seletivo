# 1. Inventário do acervo histórico

*16/12/2026. Os dados estão em [`inventario/`](inventario/); este documento diz como foram obtidos,
o que cobrem e o que não cobrem.*

## O que foi inventariado

As seis áreas do portal do Cefor, página a página, e cada publicação aberta uma vez:

| Área do portal | Publicações | De | Até |
|---|---|---|---|
| Seleção de alunos | 71 | 2022 | 2026 |
| Seleção de bolsistas e estagiários | 64 | 2022 | 2026 |
| Seleção de tutores | 49 | 2022 | 2026 |
| Assistência estudantil | 18 | 2015 | 2026 |
| Oportunidades e ações externas (pesquisa e extensão) | 21 | 2019 | 2026 |
| Editais e oportunidades da UAB | 31 | 2019 | 2026 |
| **Total** | **254** | | |

Por ano: 2015 a 2021, 18; 2022, 19; 2023, 50; 2024, 60; 2025, 59; 2026, 44; sem ano no título, 4.

Cada publicação do portal é um **processo inteiro**, e não um documento: a mesma página acumula o
edital, as retificações, os anexos, as listas, os resultados e as convocações. Por isso a unidade do
inventário é a publicação, e os 4.943 documentos ligados a elas entram classificados dentro de cada
uma: 396 editais, 208 retificações, 1.273 anexos, 172 cronogramas, 532 resultados preliminares, 356
resultados finais, 394 resultados de recurso, 699 convocações, 211 resultados de sorteio, 94 listas
de inscritos e o restante entre comunicados, matrículas e formulários.

## Como foi feito

Quatro roteiros, em [`scripts/`](scripts/), que se rodam em sequência e não precisam do GPS:

| Roteiro | O que faz | Saída |
|---|---|---|
| `coletar_acervo.py` | Percorre as seis áreas (o portal pagina de 10 em 10) e abre cada publicação uma vez, com cache em disco e pausa entre requisições | `publicacoes-do-portal.json` |
| `classificar_acervo.py` | Lê título e rótulos dos links: número e ano, espécie de cada documento, natureza do certame | `acervo.json` (intermediário) |
| `perfilar_editais.py` | Baixa o PDF do edital de cada publicação e registra páginas, resumo SHA-256, se é texto ou imagem, e a contagem de 23 termos que distinguem as formas de seleção | `perfil-dos-editais.json` |
| `consolidar_inventario.py` | Junta tudo e atribui a família | `inventario.json`, `inventario.csv` |

Foram 289 requisições de página e 252 de documento ao portal, uma de cada vez. Os PDFs ficam fora do
repositório: o inventário guarda o endereço, o tamanho e o resumo de cada um.

## O que cada linha traz

`inventario.csv` tem uma linha por publicação: ano, número, título, área do portal, natureza do
certame, família, **de onde veio a família**, qualidade do documento, páginas, situação da extração,
data de publicação, endereço da publicação, endereço do edital, resumo do PDF e a contagem dos
documentos da página. A lista completa de documentos de cada publicação, com rótulo e endereço, está
em `publicacoes-do-portal.json`.

| O que o pedido previa | Onde está | Como foi preenchido |
|---|---|---|
| Número e ano | `numero`, `ano` | do título, por expressão regular |
| Título e objeto | `titulo` | do portal |
| Categoria no portal | `area_do_portal` | da coleta |
| URL da publicação e do edital | `url_da_publicacao`, `url_do_edital` | o edital é o link rotulado "Edital" (o consolidado, quando há) |
| Unidade ou programa, público-alvo | na matriz, para os 53 lidos | só a leitura os afirma |
| Tipo de processo seletivo | `tipo_de_processo`, `familia` | título e termos; leitura, para os 53 |
| Documentos complementares | `documentos_da_publicacao` e o arquivo de publicações | rótulo de cada link |
| Disponibilidade e qualidade | `qualidade_do_documento`, `paginas` | do PDF baixado |
| Situação da extração | `situacao_da_extracao` | deste trabalho |

## Cobertura alcançada

| Camada | Quantos | Sobre o quê |
|---|---|---|
| Publicações inventariadas | 254 de 254 | tudo o que as seis áreas listam |
| Edital obtido em PDF com texto | 227 (89%) | perfil de termos de todo o acervo acessível |
| Edital lido inteiro, com ficha na matriz | 53 (21%) | ver [`02-matriz-e-familias.md`](02-matriz-e-familias.md) |
| Edital extraído no contrato da importação e verificado contra o PDF | 8 | um por modelo |

## Limitações

- **22 editais não estão mais no endereço que o portal aponta.** O portal devolve a página de
  navegação no lugar do arquivo. São 13 de 2022, 4 de 2023 e 5 mais antigos: o acervo anterior a
  2023 está incompleto na origem.
- **3 editais são PDF de imagem** (73/2026 e 62/2026, de bolsistas, e 42/2026, da área da UAB). Não
  há OCR instalado neste ambiente; nenhum deles foi escolhido como referência, e nenhum foi lido.
- **2 publicações não têm link de edital** (160/2023 e 15/2023).
- **As áreas de alunos, bolsistas e tutores começam em 2022 no portal.** Editais anteriores não são
  listados; só a assistência estudantil recua a 2015.
- **Não houve duplicidade entre as áreas**: nenhuma publicação aparece em duas. A área "Editais e
  oportunidades da UAB" não repete os editais de bolsistas da UAB, que estão na área de bolsistas:
  ela publica as seleções internas (coordenador de curso, propostas de cursos, eleições, bancas).
- **A área "Oportunidades e ações externas" não é divulgação de terceiros.** As 21 publicações são
  seleções do próprio Cefor para pesquisa e extensão (bolsistas, oficineiros, parcerias). A primeira
  classificação as deu todas por divulgação externa, pela área; a leitura corrigiu.
- **A família de 174 editais vem da contagem de termos, e não de leitura** (`familia_por: termos`).
  Serve para dizer quantos editais têm a forma de cada família. Não é afirmação sobre cada um, e há
  um limite que o inventário declara: nos editais de bolsistas e tutores com reserva de vagas, a
  palavra "entrevista" serve à entrevista de mérito e à de verificação da autodeclaração, e a
  contagem não as separa.
- **Retificações, resultados e convocações foram contados, e não lidos.** O que se leu foi o edital
  de abertura na versão que o portal publica como vigente — a consolidada, quando existe.
