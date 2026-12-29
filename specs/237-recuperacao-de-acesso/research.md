# Pesquisa e decisões: Recuperação de acesso (237)

Conferido sobre `460fa5f4d` e reconferido sobre `3360dca76`, a ponta do PR #768 em 28/12/2026. Caminhos relativos a `backend/processo_seletivo/`.

## O que a redução de escopo tirou

Itens que o usuário já tinha aprovado, e o destino de cada um.

| Item | Destino | Por quê |
|---|---|---|
| Permissões próprias para instruir e aprovar | **Fica**: duas permissões, nenhum papel novo | Poder consultar não pode bastar para trocar o acesso de alguém. São duas linhas no mapa dos papéis |
| Recebimento, instrução, aprovação e efetivação | **Ficam**, como histórico do pedido | O GPS já os grava. Só o recebimento é digitado |
| Vencimento original | **Procedimento** | Já está na convocação e no histórico dela |
| Sinais de possível fraude | **Fica o que já existe** | A página da pessoa (`236`) já mostra o último uso, a recusa do correio e as mudanças de e-mail |
| Conferência das demais credenciais | **Deixou de ser preciso** | Quem se recupera perdeu todos os e-mails: todos saem, inclusive um que alguém tenha posto |
| Representação | **Procedimento** | Vai no motivo, que fica na trilha |
| Modelo do requerimento e resposta à pessoa | **Procedimento** | São textos |
| CPF da prova digitado pela equipe | **Deixou de ser preciso** | A titular informa o CPF ao entrar. Conta errada não abre. A equipe compara com o CPF mascarado, que já está na página |
| Autoridade institucional | **Espera** | Só o Cefor opera. O GPS recusa o caso |
| Botão para contestar | **Espera** | O contato no aviso basta, e a equipe encerra o pedido |
| Conta sem inscrição | **Caiu**, por decisão do usuário | A pessoa entra com outro e-mail |

## O que foi verificado em execução

Num banco de teste próprio, com arquivos fora do repositório:

- **O CPF não impede recomeçar.** Com inscrição começada na conta perdida, uma conta nova com o mesmo CPF abriu inscrição no mesmo Edital e Perfil, sem caso de CPF coincidente. `cpf_normalizado` não é único, e o caso só nasce entre inscrições enviadas
  (`coincidencias/application/casos.py:46`).
- **A brecha do e-mail removido existe**: provada a caixa, o convite aparece, e o CPF abre a conta. A sessão aberta por ela também continua.
- **O filtro da D-001 fecha a brecha.** Com ele, 2164 testes de identidade, portal, autorização e apoio passaram, e dois falharam: os que o PR #768 acrescentou para o aviso ao principal nessa mesma porta
  (`tests/acceptance/portal/test_reencontrar_participacao.py`), que deixa de existir.

## D-001 — O endereço histórico só alcança conta sem e-mail provado

**Decisão**: `associacao.correspondencia_historica` passa a ignorar a conta que já tem credencial, e `credencial_com_correspondencia` passa a perguntar a ela, endereço por endereço, em vez de fazer consulta própria. É uma regra num lugar só, e é o que faz o
convite aparecer para quem já tem conta vazia com o e-mail aprovado.

**Por quê**: a confirmação de participação anterior nasceu para as contas de antes do login, que não têm e-mail provado (FR-050 da `010`). Desde então, a inscrição grava o principal, que é sempre provado. Um endereço de inscrição que não está na conta é,
portanto, um que saiu dela. Numa instalação nova, a porta só servia à brecha.

**Sobra código**: a conta que essa porta ainda alcança não tem principal, e o aviso que o PR #768 pôs em `acesso_reconciliar` (`portal/views.py:1610-1633`) fica sem quem avisar. Sai junto, com a nota de 28/12 da FR-018b.

**Recusado**: uma tabela de e-mails perdidos, com gravação na remoção e na recuperação. Diz o mesmo com mais uma tabela, e esqueceria quem removesse por outro caminho.

## D-002 — A entrada reaproveita o convite e a retomada

**Decisão**: `correspondencia_historica` devolve a conta com recuperação aprovada e válida para aquele endereço, antes de olhar o histórico. O convite, as cinco tentativas, os dez minutos e a retomada da conta vazia são os que existem. Na confirmação, havendo
recuperação, a view chama `recuperacao.efetivar`; não havendo, segue como hoje.

**Cuidados**:

- O convite dura dez minutos, e a recuperação pode ser encerrada nesse meio-tempo. A confirmação **relê** a regra pelo par **conta e e-mail provado**: um pedido novo, para outro endereço, não vale para quem tem o convite do anterior.
- `efetivar` acha a conta vazia pela credencial do e-mail aprovado, já com a trava, e não pela sessão: dois navegadores podem estar no mesmo convite.
- `retomar` leva todas as credenciais e promove a mais antiga. Na efetivação, só a aprovada fica.

## D-003 — Encerrar sessões é um instante na conta

**Decisão**: `CandidateIdentity.sessoes_desde`, nulo por padrão, e o instante da entrada guardado na sessão. `_registro`, em `portal/identidade.py`, já lê a conta a cada requisição: **só quando a conta tem o instante**, não vale a sessão estritamente mais velha que ele, nem a que não
guardou o seu. Conta sem instante aceita toda sessão, como hoje. Efetivar e remover
gravam o instante e renovam, com o mesmo valor, a sessão de quem praticou o ato.

**O instante guardado na entrada é o da prova do e-mail (`consumido_em`), e não o de agora.** Um convite deixado aberto noutro computador, vencido ou recusado, entra na conta que o e-mail abre naquele momento. Com o instante da prova, a que veio antes
da recuperação já nasce sem valer. A mesma regra fecha o acréscimo de e-mail que estava a caminho: acrescentar, trocar o principal e remover releem a sessão já com a conta travada, e a entrada relê o e-mail do mesmo jeito.

**Recusado**: apagar as sessões no banco, que não dizem de quem são sem abrir uma a uma.

**Cuidado**: `portal/views.py:675` decide o redirecionamento só pela presença da chave na sessão. Com a sessão encerrada, a chave continua lá, e o comprovante e a convocação dariam 404. Ali passa a haver uma leitura curta da
conta, e a sessão que não vale perde a chave: fica **igual a não ter sessão**, com a mesma resposta que cada página já dá. Guardar a conta lida na requisição foi recusado: as páginas que a alteram e a relêem veriam a de antes.

## D-004 — Uma regra só: o endereço ainda é da conta?

**Decisão**: em `identidade/application/endereco.py`, uma função que recebe a inscrição e um endereço gravado e devolve o que usar: o gravado, se ainda é da conta; senão, o principal. Conta sem credencial, e aviso sem inscrição (o da programação de quem avalia,
`179`), continuam no gravado.

| Quem | Muda para |
|---|---|
| `inscricoes/application/confirmacao.py:114` e `:138` | `endereco_da_inscricao`, resolvido antes da guarda |
| `coincidencias/application/avisos.py:92` | `enderecos_das_inscricoes` |
| `avisos/application/despacho.py`, ao iniciar a tentativa | a função nova |

O endereço do destinatário é append-only e não se troca. A tentativa ganha `endereco_usado`, preenchido só quando difere; leem os dois só os três pontos que mostram ou procuram o endereço (`avisos/application/selectors.py:199`,
`apoio/application/mensagens.py:194`, `apoio/application/acesso.py:144`). A ficha da inscrição passa a chamar o gravado de "E-mail na inscrição", para ninguém escrever ao perdido. O comprovante diz "Enviamos a confirmação" sem o endereço quando o da inscrição já não é da conta.

**Um guardião** lista quem pode ler `inscricao.email`, no molde de `tests/unit/inscricoes/test_quem_le_o_telefone.py`: sem ele, o próximo remetente reabre a porta em silêncio.

**Já seguem sozinhos**: convocação, lembrete, pendência, desfecho, recibo da renúncia, aviso de cancelamento e a planilha de matrícula, que leem o principal ou as credenciais.

**Recusado**: não enviar o que estava na fila. Quem apenas trocou de e-mail perderia o aviso de uma convocação.

## D-005 — Um modelo, em `identidade`, com as regras no banco

**Decisão**: `RecuperacaoDeAcesso`, mutável. As restrições garantem uma em aberto por conta e por e-mail novo, e que quem aprovou não é quem pediu. O histórico oficial é a trilha, que é append-only.

**Por que não no app `apoio`**: `tests/test_apoio_nao_decide.py` proíbe que uma regra leia os registros dele, e é a recuperação que decide quem entra.

**Recusado**: append-only com eventos. Quatro estados simples não pedem, e a trilha já guarda cada ato.

## D-006 — Duas permissões, nos papéis que existem

**Decisão**: `recuperacao:pedir`, do Apoio ao atendimento e do Gestor; `recuperacao:aprovar`, do Gestor. Em `interface/identidade.py`, com a descrição do papel Apoio corrigida. O usuário decidiu em 28/12/2026 que o Apoio registra o pedido.

**Recusado**: reaproveitar `apoio:consultar` para pedir. O pedido dispara mensagens e abre caminho para a conta, e consultar é só ler.

## D-007 — Uma página, uma rota

**Decisão**: `apoio/recuperacao.py` traz a view, e `identidade/application/recuperacao.py`, os atos. Uma rota, com o ato no formulário. O alcance é o de `procura.conta_ao_alcance`, e os blocos de acesso e prazos vêm de `apoio/application/pessoa.py`.

Quem procura a Ana pelo e-mail de que ela escreve cai na conta vazia que ela criou. A página da pessoa já leva à outra conta com o mesmo CPF (`procura.outras_contas`, EC-3 da `236`), e a da recuperação usa a mesma lista: sem isso, diria que não há o que
recuperar. A conta vazia só tem CPF se a pessoa o informou; quando não tem, acha-se a outra pelo nome ou pelo CPF.

## D-008 — Os avisos

**Decisão**: um aviso novo, do pedido, e o de mudança de credencial que já existe, com o texto próprio da recuperação. Os dois saem depois do commit, pelo `entregar` da `235`, que registra o envio. O primeiro ganha tipo próprio no registro, para a página da pessoa não dizer "mudança no acesso" quando nada mudou. A lista de situações da FR-084 passa a dezoito.

O e-mail novo encoberto usa a forma de `portal/renuncia.py` (`_oculto`), movida para onde os dois a leiam.

## D-009 — Sem chave de configuração

**Decisão**: nenhuma. O GPS não está em produção, e a validação institucional entra na lista de verificação da entrada em produção.

**Recusado**: o par de variáveis da `208`. Acrescentaria ramo e teste para uma situação que um item de lista resolve.

## De que o plano depende no PR #768

Reconferir antes de implementar, porque a homologação ainda pode mudá-las:

- `apoio/application/procura.py`: `conta_ao_alcance`, `inscricoes_da_unidade`, `outras_contas`
- `apoio/application/pessoa.py`: `ler`; `apoio/application/acesso.py`: `ler` e `_noticias`; `apoio/application/mensagens.py`: `_da_fila`
- `apoio/domain/frases.py` e `apoio/domain/nomes.py`: os nomes dos eventos e das mensagens
- `apoio/views.py` e `interface/apoio/pessoa.html`: o link e o texto do reenvio
- `identidade/application/credenciais.py`: `registrar_ato` e `reconciliar`; `identidade/application/associacao.py`: `retomar`
- `identidade/application/mensagem.py`: `entregar` e `avisar_mudanca_de_credencial`; `portal/views.py`: `_avisar_que_entrou` e `acesso_reconciliar`
- `interface/identidade.py`: o papel `apoio`; e os dois testes citados na D-001
