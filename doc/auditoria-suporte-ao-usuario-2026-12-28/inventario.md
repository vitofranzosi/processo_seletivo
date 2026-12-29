# Anexo A — Inventário do que o GPS registra e de quem consegue ler

Auditoria de suporte de 28/12/2026, sobre a `main` em `4c2ac6ef2`. Este anexo é a leitura do
código; o que foi **reproduzido em execução** está no [anexo B](perguntas.md) e é citado aqui com
«(reproduzido)». Caminhos relativos a `backend/processo_seletivo/`, salvo indicação. `MAN` é
`doc/implantacao-em-producao-ubuntu.md`.

Quatro lugares guardam informação, e o suporte alcança cada um de um jeito:

| Lugar | O que é | Quem alcança |
|---|---|---|
| **Tela** | página da gestão ou do portal | quem tem o papel; sem terminal |
| **Banco** | linha gravada que nenhuma tela mostra | quem tem `psql` no servidor |
| **Log** | journald (aplicação) e arquivos do nginx | quem tem shell no servidor |
| **Nada** | o fato não é registrado | ninguém, nunca |

## A.1 Acesso do candidato (código por e-mail)

| Fato | Onde fica | Por quanto tempo | Observação |
|---|---|---|---|
| Pediu código: endereço, finalidade, instante | Banco — `identidade.DesafioDeAcesso` (`identidade/models.py:102-177`) | **Até a limpeza diária das 03:30**: apaga os encerrados há mais de 1 h (`identidade/application/desafio.py:414-439`; `implantacao/systemd/ps-limpeza.timer`) | Nenhuma tela consulta por pessoa |
| O servidor de correio aceitou ou não | Banco — campo `envio`: `aceito`, `nao-enviado`, `""` (`models.py:131-140`), da `222` | idem | Sem motivo, sem horário próprio. (reproduzido) |
| Por que o código não saiu | Log — `code=envio_de_codigo_falhou`, só a classe do erro (`identidade/application/mensagem.py:148-163`) | journald, 180 dias propostos (`MAN:2534`) | Sem endereço e sem correlação: liga-se ao pedido só pelo horário. (reproduzido) |
| Pedido barrado por espera ou teto | Log — `espera_de_reenvio`, `limite_por_endereco`, `limite_por_origem` (`desafio.py:199-217`) | journald | **Não cria linha no banco**, e o log não tem o e-mail |
| Errou o código | Banco — contador `tentativas_codigo` | até a limpeza | Sem o instante de cada erro. (reproduzido) |
| Código fora do formato | Nada (`portal/views.py:1241`) | — | |
| Entrou | Banco — `consumido_em` | até a limpeza | É o único indício do login; `abrir_sessao` não grava nada (`portal/identidade.py:101-115`) |
| Saiu | Nada | — | |
| O código em si | Só o resumo salgado (`identidade/domain/codigo.py:20-38`) | — | O suporte não consegue lê-lo, e é assim que deve ser |

Números: validade de 10 minutos, 5 tentativas por código, 60 s entre pedidos, 5 por hora por
endereço, 30 por hora por origem (`desafio.py:39-53`; `models.py:18-19`). Não existe bloqueio de
conta: esgotar mata só aquele código.

A pessoa lê a **mesma tela** quando o código sai e quando não sai — de propósito, para não revelar
se o endereço existe (`mensagem.py:130-135`). (reproduzido)

## A.2 Conta e cadastro do candidato

| Fato | Onde fica | Observação |
|---|---|---|
| Identidade: nome, CPF declarado, nascimento, criação | Banco — `CandidateIdentity` (`identidade/models.py:35-60`) | CPF não é único e não dá acesso |
| E-mails provados, qual é o principal, quando foi provado | Banco — `CandidateEmail` (`:63-99`) | **Nenhuma tela da gestão mostra** |
| Acrescentou ou removeu e-mail | Banco — trilha, `ASSOCIAR_CREDENCIAL` / `REMOVER_CREDENCIAL`, com escopo vazio (`identidade/application/credenciais.py:217-239`) | Sem o endereço; não aparece em trilha nenhuma da gestão; o manual manda ao `psql` (`MAN:2596-2608`) |
| Trocou o principal | Nada (`credenciais.py:163-176`) | |
| Corrigiu nome, CPF ou nascimento antes do envio | Nada (`gravar_nucleo`, `credenciais.py:112-130`) | Nem o fato nem o valor anterior |
| Reconciliou ou retomou conta antiga | Nada (`portal/views.py:1610`; `associacao.py:213-239`) | A retomada move credenciais e apaga uma identidade |
| Mensagem "sua conta mudou" | Só log, e só na falha (`identidade/application/mensagem.py:167-190`) | |

O que **ninguém** consegue fazer por tela: trocar o e-mail de quem perdeu o acesso, corrigir CPF ou
nascimento depois do primeiro envio (a tela `meus_dados.html:43` manda "falar com o atendimento",
que não tem ferramenta), juntar duas contas da mesma pessoa. A `FR-090` da `010` deixa a
recuperação de acesso fora daquela versão, e as premissas da mesma spec a chamam de "manual e
institucional"; não há mecanismo.

## A.3 Inscrição

| Fato | Onde fica | Quem lê por tela |
|---|---|---|
| Abriu o rascunho | Banco — trilha `CRIAR`, agregado `Inscricao` (`inscricoes/application/rascunho.py:224`) | Ninguém |
| Salvou um passo | Banco — trilha `GRAVAR`, com instante e revisão, **sem dizer o que mudou** (`rascunho.py:377-384`) | Ninguém |
| Anexou, substituiu ou removeu documento | Banco — trilha `ANEXAR` / `REMOVER`, só o requisito (`rascunho.py:633,664`) | Ninguém |
| Arquivo atual: nome, tamanho, SHA-256, instante | Tela — ficha da inscrição (`interface/templates/interface/inscricao_detalhe.html:115-176`) | Gestor |
| **Arquivo substituído** | **Nada**: a linha é sobrescrita e o arquivo, apagado do disco (`rascunho.py:621-649`) | — |
| Enviou: instante, protocolo, versão do Edital aceita | Tela — ficha e lista; trilha `SUBMETER` | Gestor |
| **Envio recusado** (prazo, documento faltando, declaração, telefone, teto, Edital retificado) | **Nada**: a transação desfaz tudo e a view responde 200 (`portal/views.py:4214-4217`; causas em `submissao.py:219-293`) | — |
| **Upload recusado** (não é PDF, vazio, acima de 10 MiB) | **Nada** (`portal/views.py:3165-3182`) | — |
| Upload acima de 12 MB | Log do nginx, 413 (`MAN:1878`) | — |
| Falha de rede no navegador | Nada no servidor (`portal/static/portal/envio.js:133-139`) | — |
| Rascunho abandonado | Tela — seção própria da lista de inscrições (`inscricoes/application/consulta.py:153`) | Gestor |
| Confirmação por e-mail saiu ou não | Banco — trilha `CONFIRMAR_POR_EMAIL`, `detalhe={tentativa, resultado}` (`inscricoes/application/confirmacao.py:150-165`) | **Só a titular**, no comprovante |
| Cancelou | Tela — ficha; `CancelamentoDaInscricao` append-only | Gestor |

A trilha do Edital **exclui de propósito** os eventos da inscrição, exceto a conferência de
identidade (`auditoria/selectors.py:196-222`). A única saída é a API
`GET /api/v1/admin/auditoria?aggregateType=Inscricao&aggregateId=<uuid>` (`auditoria/api.py:34-50`),
que pede o UUID e fica fechada em produção.

O prazo é conferido pelo relógio do servidor, tomado no início da transação
(`shared/application/commands.py:9-10`); o término é inclusivo (`inscricoes/domain/periodo.py:122`).

## A.4 Depois da inscrição

| Fato | Onde fica | Quem lê por tela |
|---|---|---|
| Posição, nota e motivo da posição | Tela — percurso (`interface/percurso.py`, spec `230`) e "por que esta ordem" (`228`, `229`) | Quem gere a comissão, presidência, Auditor |
| Recurso interposto: protocolo, instante, objeto | Tela — `/gestao/editais/<id>/recursos` | **Só o Julgador** |
| Recurso recusado (fora do prazo, já recorrido, Edital não prevê) | Nada; resposta 200 | — |
| Convocação: itens pedidos, prazo, resposta, desfecho, lembrete, situação do aviso | Tela — convocação da pessoa (`interface/views.py:10775-10859`) | Gestão da comissão, presidência, Auditor, conferente |
| Abriu a página da convocação | Banco — trilha `CONVOCACAO_LER` (`portal/views.py:4080-4117`) | É a única leitura de tela do candidato que se grava |
| Documento da convocação, **cada versão** | Banco e tela — `ApresentacaoDeDocumento.numero` (`convocacao/models.py:810-1008`) | Conferente |
| Requerimento de Matrícula: rascunho | Banco, só o último estado, sem instante de alteração e sem trilha (`requerimentos/application/preencher.py:459-509`) | Ficha da inscrição diz "rascunho" |
| Requerimento enviado | Tela e trilha `REQUERIMENTO_ENVIAR` | Gestor, Formalização designada |
| Renúncia | Tela e trilha; `RenunciaAVaga` com protocolo | Gestão da comissão |

O candidato **não tem botão de aceitar a vaga**: o aceite é um desfecho registrado pela comissão.
A convocação por publicação ainda não publicada é invisível para ele.

Já existe, espalhada, uma função por ação que devolve **o motivo** de ela não estar disponível:
`fechamento_do_rascunho` (`inscricoes/application/suspensao.py:78-110`), `pendencias_para_enviar`
(`submissao.py:180`), `Admissao` do cancelamento (`cancelamento.py:78-131`), `motivo_da_recusa` da
renúncia (`convocacao/domain/renuncia.py:56-87`), `Disponibilidade` do requerimento
(`requerimentos/domain/disponibilidade.py:33-98`), `situacao_do_prazo` do recurso
(`recursos/application/interpor.py:693-728`) e `Impedimento` do desfecho
(`convocacao/domain/desfechos_cabiveis.py`). Não há agregador nem tela que as reúna.

## A.5 E-mails — três regimes de registro

Dezessete situações de envio, em sete módulos (`tests/test_situacoes_de_mensagem.py:83-110`), mais
o alerta operacional `implantacao/sbin/ps-alerta`. O detalhe por tipo está no
[anexo C](emails.md).

| Regime | Mensagens | Prova no banco |
|---|---|---|
| **A — fila `avisos`** | resultado, chamada, passo, convocação (carta), pendência, desfecho, lembrete, recebimento, agenda, programação de quem avalia, suspensão, retomada, coincidência de CPF | Completa e permanente: texto final, endereço congelado, cada tentativa, resultado com código SMTP |
| **B — síncrona com registro** | código de acesso, confirmação da inscrição, convocação individual, convite da central, mensagem de teste | Parcial, e diferente em cada uma |
| **C — síncrona, só log** | mudança de credencial, aviso de cancelamento, recibo da renúncia, renúncia sem efeito, abertura de caso de CPF à equipe | **Nada sobre o e-mail**; sucesso não deixa rastro nem no log |

Em nenhum regime "aceita" quer dizer entregue. Não há leitura de devolução (fora de escopo
declarado em `specs/066-avisos-complementares/spec.md:787`), o código não grava o `Message-ID`, e o
único cabeçalho próprio é `Auto-Submitted: auto-generated` (`shared/correio.py:58`).

## A.6 Trilha de auditoria

`auditoria.RegistroAuditoria` (`auditoria/models.py:6-40`), append-only: instante, ator, permissão,
escopo, operação, agregado, estados, motivo, correlação, detalhe. Sem IP, sem user agent, sem
coluna de Edital nem de inscrição; o único índice é agregado × instante.

Grava **sucesso**, na mesma transação do ato. As exceções que gravam falha: `CONFIRMAR_POR_EMAIL`,
`AVISO_PENDENCIA_ENVIO`, `CONVOCACAO_COMUNICAR`, `INTEGRIDADE` e `ARQUIVO_INDISPONIVEL`,
`OCUPACAO_DESFAZIMENTO_IMPEDIDO`, recusas da exportação à formalização.

Leituras que entram: abrir a ficha (`CONSULTAR_DOSSIE`), abrir um documento
(`CONSULTAR_DOCUMENTO`), conferir identidade com motivo (`CONFERIR_IDENTIDADE`), consultas da
convocação, instrução do recurso, formalização. Listas e páginas comuns não entram.

| Tela (todas pedem `auditoria:consultar`, do Auditor) | Filtros |
|---|---|
| `/gestao/editais/<id>/auditoria` (`interface/views.py:6716-6752`) | nenhum |
| Auditoria da comissão, por Processo (`:15628-15682`) | pessoa, operação |
| Trilha da avaliação, por Etapa (`:15326-15400`) | avaliador, protocolo, operação |
| `/gestao/trilha-da-unidade` (`interface/trilha_da_unidade.py:101-134`) | assunto |

Não há filtro por período, busca por pessoa entre Editais nem exportação.

## A.7 Log técnico e erro

- Um handler, JSON em stderr → journald (`backend/config/settings/base.py:728-741`). Campos fixos:
  `timestamp`, `level`, `logger`, `message`, `exception`, `correlationId`, `code`, `status`,
  `operation`, `actor`, `origin`, `retryAfter` (`shared/observability.py:64-90`).
- A aplicação **não** tem log de acesso; quem tem é o nginx: IP, instante, método, caminho sem
  query, status, bytes, tempo e `rid` (`MAN:1670-1671`).
- Toda resposta leva `X-Correlation-ID` (`shared/api/middleware.py:10-32`), e o nginx envia o
  `$request_id` dele. Mas só `operacao_recusada` — que só vale para a API — grava a correlação no
  log. **O traceback de um 500 sai sem ela**, embora o manual mande procurar pelo `rid`
  (`MAN:2566-2568`).
- A página de 500 diz "O erro foi nosso… fale com o atendimento", **sem código, sem horário e sem
  canal** (`shared/templates/500.html`). (reproduzido)
- Recusa de domínio em página (403, 404, 409, 422): `RecusaDoDominioMiddleware` não chama logger
  (`interface/erros.py:45-81`); resta a linha genérica do `django.request`, sem código, ator ou
  correlação.
- Não há Sentry, `ADMINS`, nem tabela de erros. O `ps-verificar` conta os 5xx do nginx a cada 5
  minutos e envia a quantidade e o `rid` do último (`implantacao/sbin/ps-verificar:64-81`).

## A.8 Papéis

Catálogo operacional em `interface/identidade.py:31-196`; catálogo de acesso em
`seguranca/acessos.py:29-79`; vínculos da comissão em `comissoes/domain/autorizacao.py`.

| Papel | O que lê de um candidato |
|---|---|
| **Gestor** | Lista e ficha da inscrição (`inscricao:consultar`), avisos, convocação, percurso — e também cancela Edital, gere comissão, suspende inscrições |
| Presidência da comissão (vínculo) | Percurso, convocação, avisos do que ela gere. **Não abre a ficha da inscrição** |
| Conferente (alocação) | Convocação e documentos do que lhe foi alocado |
| Julgador de recursos | A peça do recurso — e decide |
| Auditor | Trilhas, classificação, convocação, avisos. **Não abre ficha, documentos nem recurso** |
| Formalização | Só o que lhe foi designado |
| Captação | Só totais |
| Administrador institucional | Acessos, Unidades, Assistente, Diagnóstico. **Não lê candidato, Processo nem Edital** |
| Publicador, Elaborador, Homologador | Nada individual |

**Não existe papel de suporte.** Quem precisa ler a ficha recebe o papel de Gestor inteiro.

O Django admin não está instalado (`backend/config/settings/base.py:31-35`).

## A.9 Onde se acha uma pessoa hoje

| Tela | Busca por | Alcance | Porta |
|---|---|---|---|
| Inscrições do Edital (`interface/views.py:7021`) | nome (contém), protocolo (exato), CPF (dígitos) — `consulta.py:230-238` | **um Edital** | Gestor |
| Quadro da convocação | nome ou protocolo | um marco e uma lista | gestão, presidência, Auditor, conferente |
| Formalização | nome ou protocolo | um Edital | Formalização designada |
| Trilha da avaliação | protocolo | uma Etapa | gestão, Auditor |
| Acessos | nome ou e-mail de **servidor** | quem já entrou | administrador de acessos |

Não existe busca entre Editais, **nem busca de candidato por e-mail em tela nenhuma** — e o e-mail é
a credencial. Quem nunca abriu uma inscrição não aparece na gestão.

## A.10 "Ver como"

Não existe. O **seletor de identidade** deixa qualquer pessoa declarar quem é, sem senha, e os atos
vão à trilha com o nome escolhido; produção recusa subir com ele
(`backend/config/settings/production.py:128-132`). Não é, nem deve virar, impersonação.

O que há de mais próximo, e é bom:

- **Minhas atividades** (`interface/atividades.py`): o que a própria pessoa tem a fazer, por qual
  base o ato é dela, o que está impedido e quem resolve.
- **Quem faz o quê neste Edital** (`interface/quem_faz_o_que.py`): por fase, quem tem a base ou
  "sem ninguém". Por Edital, não por pessoa.
- **403 explicado**: diz a base que falta e a quem pedir
  (`seguranca/application/authorization.py:91-152`). O 404 não explica, de propósito.

## A.11 Sinais de incidente coletivo

Existem, no Diagnóstico do ambiente (`diagnostico/catalogo.py:228-299`), como contagens e nunca como
pessoas: códigos pedidos, aceitos e não enviados na última hora; confirmações da inscrição das
últimas 24 h; avisos parados; rotinas paradas; correio e diretório fora do ar. E os 5xx, pelo
`ps-verificar`.

Não existem: pico de código errado, tetos por origem, uploads recusados, envios de inscrição
recusados, 4xx em geral, falhas de login na gestão.

## A.12 Documentação para quem responde ao candidato

`MAN` §20.3 "Investigar", §20.4 "Lacunas da trilha" e §24 (runbook) pressupõem shell, `journalctl`
ou `psql`. Não há manual de atendimento de primeiro nível; a lacuna já estava registrada como
**CA-17, P1** ("Atendimento ao candidato sem procedimento",
`doc/auditoria-de-consolidacao-2026-10-15/matriz-pendencias.md:1531`).
