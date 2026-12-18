# Contrato: as telas e o envio da instrução

**Feature**: [../spec.md](../spec.md) · **Pesquisa**: [../research.md](../research.md)

## Rotas

| Método | Caminho | Nome | View | Novo? |
|---|---|---|---|---|
| GET | `editais/<uuid:edital_id>/recursos/instrucao` | `interface:recursos-a-instruir` | `instrucao_do_recurso.recursos_a_instruir` | sim |
| GET | `recursos/<uuid:recurso_id>/instrucao` | `interface:recurso-instrucao` | `instrucao_do_recurso.instrucao_do_recurso` | sim |
| POST | `recursos/<uuid:recurso_id>/instruir` | `interface:recurso-instruir` | `instrucao_do_recurso.instruir_recurso` | troca a porta e o módulo (R-001, R-003) |

As rotas de quem julga (`interface:recursos`, `interface:recurso`, `recurso-admitir`,
`recurso-julgar`, `recurso-documento-instruido`) não mudam.

## A porta, por ator

Toda resposta abaixo vale para as três rotas da tabela.

| Ator | Resposta |
|---|---|
| sem sessão | pedido de identificação |
| recurso ou Edital inexistente, ou de outro escopo | 404 uniforme ("Recurso não encontrado.") |
| só julga recursos | 403 com a frase das bases da gestão da comissão (`033`) |
| sem base nenhuma | o mesmo 403 |
| Gestor (`comissao:gerir`) | entra; base `comissao:gerir` |
| presidência deste Processo | entra; base `comissao:presidir` |
| presidência de **outro** Processo | 403 com a frase das bases |
| preside e julga | entra; base `comissao:presidir` |

## A lista dos recursos a instruir

**Mostra**, por recurso em curso: protocolo do recurso (link para a tela de instrução), objeto atacado,
situação (`SITUACOES`), e quantos atos de instrução já houve ("nenhum", "1 ato", "N atos").

**Não mostra**: nome de quem recorreu, nome do candidato, protocolo da inscrição, fundamentação,
tempestividade, recurso com desfecho.

**Vazia**: *"Nenhum recurso em curso neste Edital."*

**Trilha**: nenhum registro (D-005).

## A tela de instrução

Blocos, nesta ordem:

1. **Retorno** (só com `?instruido=1`): *"Instrução registrada."* O que foi anexado está no bloco 3,
   logo abaixo (UX-1651).
2. **A peça**: protocolo do recurso, objeto atacado, situação.
3. **O que já foi anexado**: por ato, a espécie ("O parecer atacado" ou "O documento — {nome}"),
   quando, por quem e a razão. Sem atos: *"Nada foi anexado a este recurso."*
4. **Se a peça está em curso:**
   - **A fundamentação**, só se `pode_anexar_documento`, com a frase de contexto *"É ela que diz qual
     documento a pessoa cita."*
   - **O formulário** *"Instruir o recurso"*, com:
     - *Anexar o parecer atacado*, se o parecer é anexável; senão, a frase de `razao_sem_parecer`, ou
       *"O parecer atacado já foi anexado."*;
     - *Anexar o documento — {nome}*, um por documento anexável, se `pode_anexar_documento`; senão,
       no lugar, a frase do que falta (FR-9956), que é a mesma do ato,
       `SEM_ALCANCE_DO_DOCUMENTO`: exige a permissão de consultar inscrições, e o parecer continua
       instruível;
     - *Razão da instrução*, opcional;
     - o botão **Instruir o recurso**.
   - A frase do que falta para anexar documento vale **sempre** para quem não pode anexar documento,
     também depois de o parecer ter sido anexado.
   - *"Não há mais o que anexar a este recurso."*, sem formulário, só quando o parecer não é anexável
     **e** quem lê pode anexar documento e já anexou todos. Para quem não pode anexar documento, com o
     parecer já anexado, a tela mostra a frase do que falta, e não o formulário.
5. **Se a peça teve desfecho:** *"Este recurso já teve desfecho ({com a decisão | com a inadmissão}).
   Não se instrui mais."* Sem formulário e sem fundamentação.

**Nunca**: formulário, botão ou texto de admissibilidade e de decisão; o motivo do juízo; a espécie,
a motivação ou o efeito da decisão; o texto do parecer; o nome de quem recorreu; o protocolo da
inscrição; link para a lista de quem julga ou para a peça de quem julga.

**Trilha de navegação**: Processos Seletivos › Processo › Edital › Recursos a instruir › {protocolo}.

**Resposta**: não armazenável (`marcar_como_privada`).

**Trilha**: em curso, um `RECURSO_INSTRUCAO_LER` por abertura (R-005). Com desfecho, nenhum.

## O envio

| Caso | Resposta |
|---|---|
| sucesso | 302 para `interface:recurso-instrucao` com `?instruido=1` |
| nada marcado | a tela de instrução, com `NADA_A_INSTRUIR` |
| recurso com desfecho entre a abertura e o envio | a tela de instrução, com `JA_ENCERRADO` |
| documento sem a permissão de consultar (POST forjado) | 403, `SEM_ALCANCE_DO_DOCUMENTO` |
| documento de outra inscrição | 404 uniforme |
| envio repetido | os mesmos atos, sem linha nova (idempotência da `036`) |

As frases são as constantes de `recursos/application/instruir.py`. Nenhuma é reescrita.

## A tela de julgamento

O formulário de instrução sai. No lugar dele, a quem tem a base da gestão e o recurso em curso, o
link **"Instruir este recurso"** para `interface:recurso-instrucao`. Os três estados do que quem julga
vê, e a frase *"o que falta e a quem pedir"*, não mudam.

## Minhas atividades e o Centro

| N | Link da linha "Instruir N recursos admitidos" |
|---|---|
| 1 | `interface:recurso-instrucao` do recurso |
| > 1 | `interface:recursos-a-instruir` do Edital |

Situação: **pendente** para quem conduz, com ou sem o papel de julgar. Link para quem a pratica ou
pode praticar como condução. Sem razão de impedimento.
