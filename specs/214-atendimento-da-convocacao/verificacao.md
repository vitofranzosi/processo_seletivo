# Verificação

## Entrega B, o aviso por e-mail

*23/12/2026, contra PostgreSQL, com o correio de teste e dados fictícios.*

| E-mail | Captura |
|---|---|
| Comparecer | [ver](capturas/b-comparecer.jpg) |
| Enviar documentos | [ver](capturas/b-documentos.jpg) |
| Nada a fazer | [ver](capturas/b-nada.jpg) |
| Convocação corrigida | [ver](capturas/b-corrigida.jpg) |

- **Suíte inteira**: 27.767 passaram, 30 pulados. Três guardiões cobraram o registro do que é novo — duas telas, uma rota e a contagem das situações de mensagem — e passaram depois dele.

**O que mudou em relação ao desenho:**

- **O aviso é gravado antes da comunicação**, e não depois: assim, a falha ao gravá-lo também fica registrada nela.
- **A correção com a mesma referência avisa de novo** (FR-11834). Calada, ela deixaria a pessoa com um prazo que caiu.
- **O aviso escrito à parte pede justificativa** quando a pessoa já recebeu o automático.

**Não conferido:** envio por um servidor de correio real, aparência no Outlook e no Gmail, leitor de tela e compreensão por pessoas (T086). Em
desenvolvimento, o e-mail só sai com `manage.py despachar_avisos`.

## Entrega C, como a pessoa atende

*23/12/2026, no navegador, contra PostgreSQL, com dados fictícios. Feita antes da B, por decisão do usuário.*

| Tela | Captura |
|---|---|
| A pergunta, na conferência de convocar | [ver](capturas/c-gestao-perguntando.jpg) |
| O que o candidato lerá, antes do botão | [ver](capturas/c-gestao-conferida.jpg) |
| *Pessoalmente* | [computador](capturas/c-orientada-1280.jpg) · [celular](capturas/c-orientada-375.jpg) |
| Documentos **e** comparecimento | [ver](capturas/c-orientada-docs-1280.jpg) |
| *Nada a fazer* | [ver](capturas/c-nada-a-fazer-375.jpg) |

- **Suíte inteira**: em duas metades, 27.696 passaram, 30 foram pulados e 3 falharam. As três eram do próprio teste ou da lista das tabelas
  protegidas, sem mudança de comportamento: corrigidas, e os arquivos delas, rodados de novo, passaram.

**O que mudou em relação ao desenho:**

- **A pergunta fica em dois lugares, e não em quatro formulários** (FR-11886): desde a `215`, os titulares, a fila e a regularização
  passam pela mesma conferência. Ela vem recolhida, com a resposta numa linha, para a página continuar cabendo na tela.
- **Quem corrige sem falar da orientação a mantém.** Apagá-la é marcar *Não informar*.
- **Documento facultativo também impede *Nada a fazer***: a página diria que não há nada a fazer ao lado de um convite a enviar.
- **A mensagem individual veio junto** (T040, que era da B). Sem isso, ela mandaria *seguir as instruções do Edital* quem a comissão
  disse não ter nada a fazer.

**Não conferido:** leitor de tela, zoom de 200%, a compreensão por pessoas (T086) e o arquivo no veraPDF, que só roda na CI.

## Entrega A2, o próximo passo

*23/12/2026. [Antes e depois](capturas/a2-resumo-computador.jpg), no navegador, contra PostgreSQL, com dados fictícios.*

| Situação | Celular |
|---|---|
| Nada pedido pelo GPS | [ver](capturas/a2-externo-375.jpg) |
| Só o Requerimento | [ver](capturas/a2-B-375.jpg) |
| Documentos, um a corrigir | [ver](capturas/a2-F-375.jpg) |
| Parte da pessoa feita | [ver](capturas/a2-B2-375.jpg) |

- **Suíte inteira**, em duas metades sobre o código final: 27.526 passaram, 30 foram pulados e 2 falharam. As duas falhas são de
  `test_jornada_do_video.py`, que a A2 não toca, por espera de 5 segundos com a máquina carregada; o arquivo, rodado sozinho, passou.
- **Navegador**, em 11 situações, a 320, 375, 768 e 1280 px: sem rolagem lateral, e a ação na primeira tela do celular.
- **Revisão do código** antes do commit: três defeitos de texto, corrigidos com teste. O acompanhamento mandava ler um trecho que
  só existe na página; quem só tinha documento condicional lia a dispensa e a advertência juntas; e a página pedia um número de
  inscrição que não mostrava.

**O que mudou em relação ao desenho:**

- **Encerrada a convocação, o segundo passo é um nome** (*Envio dos documentos*), e não um verbo, que convidaria a enviar.
- **Com a conferência terminada, o título é *Aguardar o resultado***: *aguardar a análise* contradiria a frase logo abaixo.
- **O protocolo vai escrito** na frase que diz o que informar à equipe.
- **Ler o Edital vem antes de perguntar**, quando ele traz texto sobre convocação ou matrícula. O usuário viu a tela: ela mandava
  perguntar o que o trecho, logo abaixo, já respondia. Isso alcançaria todos os convocados em três dos seis modelos.
- **A sigla GPS saiu do que o candidato lê**, também a pedido do usuário (FR-11823).

**Não conferido:** leitor de tela, zoom de 200% e a compreensão por pessoas (T086).

# Verificação da Entrega A

*23/12/2026. Navegador de verdade, contra PostgreSQL, com dados fictícios. O curso aparece como "Perfil" porque é o nome do
cenário de teste.*

| Situação | 1280 px | 375 px |
|---|---|---|
| Fora do GPS, aberta | [ver](capturas/externo-1280.jpg) | [ver](capturas/externo-375.jpg) |
| Fora do GPS, prazo vencido | [ver](capturas/externo-vencido-1280.jpg) | [ver](capturas/externo-vencido-375.jpg) |
| Fora do GPS, Processo encerrado | [ver](capturas/externo-encerrado-1280.jpg) | [ver](capturas/externo-encerrado-375.jpg) |
| Fora do GPS, vaga aceita | [ver](capturas/externo-aceito-1280.jpg) | [ver](capturas/externo-aceito-375.jpg) |
| Só o Requerimento, a enviar | [ver](capturas/B-1280.jpg) | [ver](capturas/B-375.jpg) |
| Só o Requerimento, enviado | [ver](capturas/B2-1280.jpg) | [ver](capturas/B2-375.jpg) |
| Documentos, um a corrigir | [ver](capturas/F-1280.jpg) | [ver](capturas/F-375.jpg) |
| Documentos, todos conferidos | [ver](capturas/H-1280.jpg) | [ver](capturas/H-375.jpg) |
| Documentos, prazo vencido | [ver](capturas/G-1280.jpg) | [ver](capturas/G-375.jpg) |
| Documentos, vaga aceita | [ver](capturas/I1-1280.jpg) | [ver](capturas/I1-375.jpg) |

O acompanhamento do primeiro caso: [ver](capturas/externo-acompanhamento.jpg).

## O que se conferiu

- Sem rolagem horizontal a 320, 375, 768 e 1280 px, e nenhuma violação da política de conteúdo.
- A 375 × 812, a ação principal está na primeira tela.
- Uma ação principal onde há o que fazer; nas demais, um link.
- O trecho do Edital abre e fecha pelo teclado.

## O que mudou em relação ao desenho

- **Processo encerrado:** nenhum passo é *agora*. O desenho dizia que estava com a comissão, e ali ninguém mais registra.
- **Resultado desfavorável:** o bloco é neutro, e não verde.
- **Conferência terminada:** a frase que a `154` pedia e que não existia no código entrou.
- **"Minhas inscrições":** com o Processo encerrado, o cartão deixa de mostrar prazo.
- **Sem canal de atendimento cadastrado:** a página não diz *"o atendimento institucional"* (`156`).

## O que não se conferiu

- **A desistência recolhida**: nas capturas ela ainda é a de antes. A nova está na sessão do refinamento da `208`.
- **Zoom de 200%** e leitor de tela.
- **O percurso inteiro do e-mail ao envio do Requerimento num teste só** (E2E-3).
- **A leitura comum com a gestão** (FR-11807), que espera a `211`.
