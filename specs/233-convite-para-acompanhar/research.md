# Research: Convite para acompanhar as inscrições

## D-001 Quem acompanha é o e-mail, e não o convite

O código prova o controle de uma caixa. Provado, o painel mostra tudo o que aquele e-mail acompanha, e o convite que chega depois aparece sozinho. Um acesso por convite pediria um código por
Edital à mesma pessoa.

## D-002 O código é o da `010`, com finalidade própria

O desafio já tem validade, tentativas, limite por endereço e por origem, e consumo atômico. A finalidade `ACOMPANHAR` impede que um código de candidato abra o painel, e o contrário. Sem alvo: a
prova é do e-mail, e um código preso a um convite seria recusado no link do outro. O convidado **não** ganha identidade de candidato.

## D-003 O cookie, e não a sessão da gestão

Um cookie assinado, restrito ao caminho da central, com o identificador do convite e o instante do código. Não leva o e-mail, não abre nenhuma outra página e não autoriza sozinho: a cada consulta o convite é relido.
A sessão do Django serviria à gestão inteira, e o prazo dela é o de quem trabalha ali.

## D-004 Convida quem gere a comissão

A pergunta "quem conduz este Processo?" já tem dono (`pode_gerir_comissao`, da `015`): o papel ou a presidência. Uma permissão nova faria a presidência depender de um papel.

## D-005 O convite mora na `captacao`

A app continua ponta: nenhuma outra a importa. A consulta do painel continua sem gravar nada (FR-13414 da `232`), e o que grava está nos módulos do convite.

## D-006 A encerrada fica por 30 dias, menos na televisão

A `232` tirava da tela a seleção que encerrou. Isso deixaria o painel vazio no dia em que o número final interessa a quem trabalha com ele. Ela fica por 30 dias, marcada como encerrada e depois das
abertas, para o convidado, a presidência, o Gestor e o papel Captação. Primeiro só os dois primeiros a viam, e o usuário a estendeu a todos em 28/12/2026. Os totais são os do que está na lista. A
televisão continua só com o que está em andamento.

## D-007 O link abre a página, e o código sai por um botão

Leitores de e-mail e antivírus abrem links sozinhos. Se abrir enviasse o código, cada verificação gastaria um dos cinco pedidos por hora.
