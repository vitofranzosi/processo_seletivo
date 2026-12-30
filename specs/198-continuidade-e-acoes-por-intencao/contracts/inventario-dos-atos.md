# Contrato: o inventário dos atos da gestão (198, FR-10008 a FR-10010)

*Levantado em 18/12/2026 na `main` `ef90d7f6`, rota a rota (R-001). A fonte que a suíte confere é o
inventário em `backend/tests/interface/test_continuidade_dos_atos.py`; este documento é a leitura para gente,
e as duas listas mudam juntas. Os números de linha são da `main` daquele dia.*

## A regra (FR-10009, D-003 da spec)

| Forma | Quando | O que a resposta tem |
|---|---|---|
| **Centro** | o ato encerra o trabalho da tela | volta à página do Edital, com a frase do ato no alto; o Centro responde ao resto |
| **marco** | o ato é de uma tela do marco (`127`, `139`) | o bloco "Próximo nesta lista", "Ainda neste marco" e a volta |
| **bloco** | o ato deixa trabalho na mesma tela | a frase do gravado, "Em seguida, neste Edital" (≤ 3, recortado) e a volta |
| **série** | o ato se repete por item na mesma tela | a frase do gravado, o "próximo" da própria tela e a volta |
| **bastão** | a cadeia da Retificação | a frase com o nome do ato, o bastão "Aguardando ‹papel›" da `103` (o passo seguinte **da Retificação**, R-006) e a volta |
| **fora** | não é ato sobre um Edital, ou não grava ato | nada desta spec |

**"Hoje"**: ✓ já tem a forma; **parcial** tem parte; ✗ não tem.

## Rotas de ato sobre um Edital

| Rota (`interface:`) | View | Hoje | Forma | O que muda |
|---|---|---|---|---|
| `ato` (submeter, homologar, devolver, revogar-homologacao, publicar, encerrar, cancelar) | `views.py:4782` | ✓ volta a `detalhe?ato=` | Centro | nada |
| `comunicado-rascunho` (publicar), `comunicado-sem-efeito` | `comunicados.py:220`, `:415` | ✓ volta ao Edital | Centro | nada |
| `suspender-inscricoes`, `retomar-inscricoes` | `suspensao.py:170`, `:176` | ✓ volta ao Edital | Centro | nada (achado lateral em R-015) |
| `atestar` | `views.py:11697` | ✓ volta à convocação, ou ao Edital | marco | nada |
| `emitir-ordenacao`, `emitir-corte`, `continuar-corte` | `views.py:8762`, `:11813`, `:11898` | ✓ | marco | nada |
| `publicar-relacao-do-sorteio`, `observar-ocorrencia-do-sorteio`, `realizar-sorteio`, `anular-sorteio` | `views.py:14209` a `:14339` | ✓ | marco | nada |
| As 11 rotas da ocupação (`emitir-apuracao`, `causar-faixa`, `acrescentar-vagas`, `desfazer-acrescimo`, `sequencia-de-convocacao`, `historia-externa`, `acrescimo-no-perfil`, `desfazer-lote`, `chamada-externa`, `declarar-nao-preenchida`, `desfazer-nao-preenchida`) | `views.py`, `views_da_sequencia.py`, `views_da_nao_preenchida.py` | ✓ | marco | nada |
| `convocar`, `convocar-titulares`, `nao-atendimento-dos-vencidos`, `confirmar-vagas-em-lote` (251), `emitir-pendentes`, `avisar-pendencias`, `desfechar`, `comunicar-convocacao` | `views.py:10797` a `:11670` | ✓ | marco | nada |
| `conferir-documento`, `pedir-aviso-de-pendencia` | `views.py:10518`, `:10717` | ✓ na página inteira; com htmx, "Próximo a conferir" | série | a confirmação sem recarga ganha a volta ao Centro quando não há mais documento a conferir |
| `gesto-do-marco` (ordenar, cortar, apurar, publicar) | `views.py:12565` | parcial: desfecho, sem próximo nem volta | marco | o bloco do marco (FR-10027) |
| `publicar-resultado` | `views.py:12245` | parcial: frase, sem próximo nem volta | marco | o bloco do marco (FR-10027) |
| `recurso-julgar` | `views.py:13791` | ✓ "Em seguida" escrito no modelo | bloco | passa a usar o parcial comum (FR-10015) |
| `recurso-admitir` | `views.py:13697` | ✗ nem a frase | bloco | frase, "Em seguida" (recurso, instruir), volta |
| `recurso-instruir` | `instrucao_do_recurso.py:131` (desde o #649, a tela própria da `197`) | parcial: "Instrução registrada." | bloco | "Em seguida" (recurso, instruir) e a volta ao Centro e aos recursos a instruir |
| `publicar-resultado-da-etapa` | `resultados_da_etapa.py:22` | ✗ **sai para o portal** | bloco | responde na gestão, com o link do documento (FR-10011) |
| `publicacoes-das-inscricoes` | `inscricoes_publicadas.py:45` | parcial: frase e "Voltar ao Edital" | bloco | "Em seguida" (a natureza da publicação das inscrições vem com o #648) |
| `validade-do-processo-seletivo` | `views.py:14510` | parcial: frase | bloco | "Em seguida" e volta |
| `distribuicao` (distribuir, confirmar rodízio), `distribuicao-remover` | `views.py:7658`, `:7564` | parcial: frase; trilha sem Edital | bloco | "Em seguida", volta, trilha (FR-10012, FR-10013) |
| `impedimentos` | `views.py:7234` | parcial: frase; trilha sem Edital | bloco | idem |
| `consolidar-resultados` | `views.py:7361` | parcial: frase; trilha sem Edital | bloco | idem |
| `encaminhar-ao-vivo` | `verificacao.py:72` | parcial: frase; trilha sem Edital | bloco | idem |
| `registrar-ocorrencia` | `views.py:7458` | parcial: frase; trilha sem Edital | bloco | idem |
| `reabrir-avaliacao` | `views.py:7329` | parcial: frase; trilha sem Edital | bloco | idem |
| `agenda-configurar`, `agenda-publicar`, `agenda-reenviar`, `agenda-remarcar`, `agenda-cancelar` | `agenda_da_etapa.py:341` a `:1386` | parcial: frase; trilha com Edital | bloco | "Em seguida" e volta |
| `agenda-preencher`, `agenda-agendar`, `agenda-liberar` | `agenda_da_etapa.py:768` a `:860` | parcial: frase; volta ao dia | série | a volta ao Centro |
| `aviso-do-resultado`, `aviso-do-passo`, `aviso-da-chamada`, `aviso-reenviar`, `aviso-interromper` | `avisos.py:190` a `:615` | parcial: frase; trilha com Edital | bloco | "Em seguida" e volta |
| `formalizacao-definicao`, `formalizacao-designar`, `formalizacao-designacao-revogar` | `views_formalizacao.py:511` a `:629` | parcial: frase | bloco | "Em seguida" e volta |
| `retificar`, `retificacao-editar`, `retificacao-ato` (submeter, homologar, publicar, devolver, cancelar) | `views.py:5060`, `:5354`, `:5743` | parcial: bastão "aguardando ‹papel›"; frase genérica "Ato registrado." | bastão | a frase nomeia o ato; o bastão continua sendo o "Em seguida"; volta ao Edital (FR-10014, R-006) |
| `coincidencias-detalhe` (consulta, manifestação, complemento, reenvio, decisão) | `coincidencias/interface/views.py:282` | parcial: frase; trilha sem Edital | bloco | "Em seguida" e volta. A trilha fica como está (R-015) |
| `publicacao-de-convocados` | `views.py:11442` | parcial: frase, links do portal | bloco | "Em seguida" e volta |

## Rotas fora, por grupo

| Grupo | Rotas | Por que fora |
|---|---|---|
| Processo | `processo-ato`, `comissao` (a Equipe, que desde a `250` traz também a alocação) | ato sobre o Processo, e não sobre um Edital; a página do Processo é o retorno deles |
| Elaboração | `compor-etapa`, `anexos`, `reaproveitar`, `importar-confirmar`, `importacao-conferir-item`, `edital-criar`, `processo-criar`, `modelo-de-edital-aplicar`, `modelo-de-referencia-aplicar` | o Edital não está publicado: não há Centro nem andamento; o compositor é o retorno |
| Rascunho de comunicado | `comunicado-novo`, `comunicado-descartar` | grava rascunho, e não ato publicado |
| Downloads | `relatorio-do-edital-pdf`, `relatorio-consolidado-pdf`, `kit-de-divulgacao-exportar`, `exportar-matriculas`, `formalizacao-verificar`, `formalizacao-baixar`, `formalizacao-exportar-pessoa`, `mesa-video-abrir` | a resposta é um arquivo |
| Fragmentos | `agenda-capacidade` | devolve um pedaço de tela, e não é ato |
| Mesa do avaliador | `mesa-avaliacao-gravar`, `mesa-avaliacao-concluir`, `mesa-video-abrir` | trabalho do avaliador, inscrição a inscrição: o retorno é a próxima inscrição ou a Mesa (`012`), e o Edital não é a unidade do trabalho dele |
| Consulta registrada | `conferir-identidade` | revela o CPF com motivo (`180`); não muda o andamento do Edital |
| Sessão e assistente | `identificar`, `sair`, `unidade-ativa`, `entrar-institucional`, `assistente*` | não são atos do certame |
| Administração | acessos, unidades, assistente, modelos de Edital e de aviso, autoridades | não são sobre um Edital |

## As contas

| | Rotas |
|---|---|
| Já com a forma, sem mudança | 31 (5 Centro, 26 marco) |
| Ganham o bloco do marco | 2 |
| Ganham o "Em seguida" (bloco) | 27, mais `recurso-julgar`, que já o tem e passa ao parcial comum |
| Ganham a frase com o nome e a volta (bastão) | 3 |
| Ganham ou completam a volta (série) | 5 |
| Sobre um Edital, no total | 69 |
| Fora, com o motivo | 60 |
| Aceitam `POST` na gestão (o que o guardião confere) | 129 |
| Saíam da gestão | 1 (a publicação do resultado da Etapa, contada no bloco) |

**Revisto na implementação (18/12).** Contra o levantamento de antes: a Mesa do avaliador e a
conferência de identidade saíram para *fora* (não são atos sobre o Edital, e a volta ao Centro não
serve a quem avalia); a cadeia da Retificação ganhou forma própria, *bastão*; a publicação das
convocações, que faltava, entrou como *bloco*. O guardião é o resolvedor de URLs, e por isso o
inventário do teste lista as 129 rotas que aceitam `POST`, as de fora inclusive.

As contagens são de rota, e não de ato multiplexado: `ato` são sete atos numa rota.
