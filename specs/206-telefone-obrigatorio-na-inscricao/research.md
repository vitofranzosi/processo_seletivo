# Pesquisa: Telefone obrigatório no envio da inscrição

As decisões de produto estão na spec (D-001 a D-007). Aqui ficam as escolhas técnicas, cada uma com o
que foi lido no código em 22/12/2026, sobre a `main` em `5506cbf9`.

## R1 — Nenhuma migration, e nenhuma restrição no banco

**Escolha**: a regra mora no comando. `Inscricao.telefone` continua `CharField(30, blank=True)`.

**Por quê**: um `CHECK` de "enviada tem telefone" seria validado contra as linhas que existem, e as
enviadas de antes não o têm. Elas não podem ser escritas (gatilho da `inscricoes/0007`) e não devem
ser (FR-11015). Um `CHECK ... NOT VALID` deixaria no esquema uma regra que o banco não cumpre.

**Alternativas recusadas**: coluna de corte ("exigido a partir de"), que repetiria o problema da data
de implantação que a `178` já descreve em `comprovante_em_pdfa`; e gatilho na transição, que duplica
no banco uma regra de formato que muda com a lista de DDDs.

## R2 — A recusa é um passo do envio, depois da data de nascimento

**Escolha**: em `enviar_inscricao`, logo depois do passo "5b" (`birth_date_required`):
`DomainError("phone_required", "Falta informar um telefone válido em Sua inscrição.", 422)`, lido
da inscrição travada.

**Por quê**: é a mesma família de recusa — dado pessoal que falta — e fica antes de documentos e
declarações pela mesma razão que a data: a pessoa precisa saber disso antes de marcar o que for
marcar na revisão. A ordem das demais não muda (FR-11005), e
`tests/integration/inscricoes/test_submissao.py` é quem a prende.

**Lê da inscrição, e não do contrato de identidade**: o telefone é da inscrição (*D-004*). A leitura é
da linha travada por `_rascunho_travado`, a mesma que o ato vai promover.

## R3 — A validação aperta no mesmo módulo, com duas perguntas

**Escolha**: em `inscricoes/domain/pessoais.py`:

- `DDDS`, o conjunto dos 67 códigos de área em uso no Brasil;
- `telefone_valido(valor)` continua respondendo "vazio, ou um telefone aceitável", agora com DDD
  existente, onze dígitos começando por 9 depois do DDD e a recusa dos dígitos todos iguais;
- `telefone_serve_para_enviar(valor)`: não vazio e válido.

**Por quê**: o rascunho continua aceitando vazio (FR-11002), e quem grava o rascunho já chama
`telefone_valido`. Mudar o sentido da função quebraria esse chamador; dar à pergunta do envio um nome
próprio deixa as duas legíveis.

**Rascunho com número que deixou de ser válido**: um rascunho de antes pode guardar um DDD que não
existe. O envio o recusa pela mesma frase, e a revisão o mostra como pendência. Não há migração de
dados: rascunho não é ato.

**O `+55` sai antes de tudo** (revisão de código de 22/12): `_numero_nacional` tira o código do país
quando o valor começa por `+`, e `telefone_valido` e `formatar_telefone` passam por ela. O script do
portal faz o mesmo, para quem cola ou autopreenche; e o campo pede `tel-national` e aceita vinte
caracteres, porque `+55 (27) 99999-0000` tem dezenove e era cortado em dezesseis. Sem o `+`, doze ou
treze dígitos começando por 55 continuam recusados: ali o 55 é DDD.

**O script não conhece a lista de DDDs**: `telefone.js` continua conferindo só o comprimento. Duplicar
a lista no cliente criaria duas fontes; o servidor decide, e a mensagem dele volta ao campo.

## R4 — O ponto de partida: no nascimento do rascunho e na tela

**Escolha**: uma função, `telefone_de_partida(identity_subject, exceto=None)`, em
`inscricoes/application/rascunho.py`: o telefone da inscrição enviada ou cancelada mais recente
daquela identidade que tenha telefone válido, ou `""`.

- `abrir_inscricao` a chama ao criar o rascunho (FR-11011). É uma consulta a mais, só na criação.
- a view `inscricao` a chama quando o rascunho está sem telefone, depois de tentar o celular do
  Requerimento enviado da própria inscrição (FR-11014). O valor vai ao campo, e só é gravado quando a
  pessoa segue.

**Por quê nos dois lugares**: o nascimento faz o Requerimento aberto em seguida já receber o telefone
pela FR-379 da `029`, sem mudar a `029`. A tela cobre os rascunhos que existem hoje sem telefone e o
caminho inverso do Requerimento, que só existe depois de o rascunho nascer.

**Pela identidade, e não pelo CPF** (FR-11012): `identity_subject` é a chave. Duas identidades com o
mesmo CPF declarado, o caso da `182`, não se enxergam.

**Só o que passa na validação nova**: o celular do Requerimento é texto livre, e o telefone de uma
inscrição antiga pode ter DDD inexistente. Um ponto de partida inválido faria a tela oferecer um
número que ela mesma recusa.

**Alternativa recusada**: só na tela. O Requerimento aberto antes de a pessoa seguir nasceria sem o
celular, e ela digitaria o telefone lá e veria o campo da inscrição vazio na volta.

## R5 — O campo é `required`, e a escolha de modalidade continua passando

**Escolha**: `required aria-required="true"` no campo, com a marca `*` que a modalidade já usa.

**Por quê**: `modalidade.js` guarda a escolha com `form.submit()`, que não dispara a validação nativa.
O botão "Revisar inscrição" dispara: o navegador segura a pessoa na tela e põe o foco no campo
(FR-11003) antes de qualquer ida ao servidor. Sem JavaScript, a escolha de modalidade já é guardada
só ao avançar, e o comportamento é o mesmo de hoje.

**A frase do campo vazio**: `telefone.js` dá ao campo vazio a mesma frase do servidor, com o exemplo de
formato, no lugar do "Preencha este campo" do navegador. `form.submit()` não lê essa validade, e a
escolha de modalidade continua passando.

**O servidor não confia nisso**: ver *R6*.

## R6 — Seguir sem telefone grava o resto e fica na tela

**Escolha**: no `POST` de `inscricao`:

1. número digitado e inválido → recusa, nada é gravado (como hoje);
2. senão, grava (`gravar_dados`), com o telefone que veio, vazio inclusive;
3. `acao=guardar` → volta à tela, como hoje;
4. senão, telefone vazio → fica na tela com a recusa junto ao campo e o foco nele;
5. senão → revisão.

**Por quê gravar antes de recusar**: a tela relê a modalidade do banco. Recusar sem gravar devolveria
a modalidade anterior a quem só esqueceu o telefone — o caso mais comum desta mudança —, e a lista de
documentos não seria recalculada.

**O foco**: quando a recusa é só a do telefone, ela é escrita junto ao campo, o campo recebe
`autofocus`, `aria-invalid` e `aria-describedby`, e o bloco do alto não leva `data-recusa`. Com outra
recusa junto, vale o bloco do alto, como hoje.

## R7 — A revisão mostra a linha sempre, e não oferece o envio sem telefone

**Escolha**: `_pendencias_da_revisao` ganha `telefone_pendente`. A linha "Telefone" de "Seus dados"
aparece sempre: o número, ou "Falta informar" com o link para o campo. Com `telefone_pendente`, a
revisão mostra a recusa e não o formulário de envio, como faz com documento pendente.

**Por quê separado de `pendencias`**: a lista é de coisas a "enviar" ("Falta enviar: …"), e o telefone
se informa. Misturar daria "Falta enviar: Telefone".

**A ordem das recusas do comando não é tocada**: a decisão sobre "cada pergunta do seu dono" que a
revisão já segue continua valendo.

## R8 — O comprovante não muda

O comprovante da página e o do PDF já mostram o telefone só quando ele existe. As enviadas de antes
continuam sem a linha, e as novas sempre a terão. Nenhum dos dois escritores do PDF é alterado, o
congelado da `178` inclusive (FR-11017).

## R9 — A suíte: uma constante, e os que enviam pelo comando a informam

**Escolha**: `TELEFONE = "(27) 99999-0000"` em `tests/fixtures/candidato.py`. Cada helper que monta um
rascunho para enviar pelo comando passa a gravá-lo.

**O que não muda**: `tests.fixtures.comissao.inscrever`, usada por mais de cem arquivos, cria a
inscrição pelo ORM e a promove pelo queryset. Ela não passa pelo comando, e continua representando
também a inscrição de antes desta mudança.

**Medido antes de planejar**: 39 arquivos de teste chamam `enviar_inscricao` sem citar telefone; quase
todos têm uma chamada a `gravar_dados`, onde o telefone entra.

## R10 — Convivência com a `205`

A `205` (PR 687, aberto em 22/12) mexe em `rascunho.py`, `submissao.py`, `views.py`, `inscricao.html`,
`revisao.html` e `inscricao_detalhe.html`. Esta feature se implementa sobre a `main` de hoje. Quem
entrar depois resolve conflito de texto nesses arquivos e na tabela do README; não há conflito de
regra: a recusa da residência e a do telefone são passos distintos do envio.
