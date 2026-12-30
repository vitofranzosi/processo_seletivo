# Feature Specification: A origem da página pública e a avaliação do candidato

**Feature Branch**: `claude/256-origem-da-pagina-publica` e `claude/256-avaliacao-do-candidato`, um PR cada, empilhados

**Created**: 2026-12-30

**Status**: aprovada pelo usuário em 30/12/2026, a partir do estudo `doc/estudo-indicadores-do-assistente-2026-12-30.md`.

**Input**: quando a página pública abrir, a instituição quer saber o que os candidatos perguntaram e se as respostas serviram. Dois dados não se
reconstroem depois: de onde veio cada pergunta, e se a resposta esclareceu.

> Faixa: FR-16100 a FR-16114, SC-9100 a SC-9104, UX-4800 a UX-4804. Tetos medidos em todas as worktrees em 30/12/2026: 16006, 9001 e 4709.
>
> Nasceu como 256 e passou a 257 em 30/12/2026: o encerramento com recurso já usava o número. As branches guardam o antigo.

## As decisões do usuário (30/12/2026)

1. A página pública tem origem própria, separada do piloto da gestão, da avaliação e do Experimentar. A exportação e a exclusão do piloto não a alcançam.
2. A avaliação existe desde a primeira disponibilização pública: "Essa resposta esclareceu sua dúvida?", Sim ou Não, opcional, alterável e sem comentário.
3. O Não orienta o contato com a comissão, pelo canal do Edital.
4. Não se pergunta se a pessoa teria procurado a equipe: seria intenção hipotética, lida como atendimento evitado.

## Fora do escopo

- **a retenção e a página da gestão**: têm proposta e protótipo apresentados antes de serem implementados, e spec própria;
- a abertura pública em produção e os requisitos pendentes dela (`RA-1` a `RA-12`, na spec da `170`);
- exportação, painel institucional, assunto por IA, permissão nova, integração com e-mail, estimativa de atendimentos evitados;
- a mensagem de privacidade do painel, que depende do prazo e vai na proposta.

## User Scenarios

### US1 — Contar só o que veio da página pública (P1)

1. **Given** uma pergunta livre e uma sugerida na página pública, **Then** as duas ficam com a origem da página, e não com a do piloto.
2. **Given** uma pergunta na tela técnica ou no protótipo da gestão, **Then** a origem continua a do piloto.
3. **Given** trocas das quatro origens, **When** alguém exporta as conversas do piloto ou exclui os registros dele, **Then** as da página ficam fora.

### US2 — Dizer se a resposta serviu (P1)

1. **Given** uma resposta mostrada, **When** o candidato escolhe Sim, **Then** lê um agradecimento curto e pode alterar.
2. **Given** uma resposta mostrada, **When** escolhe Não, **Then** lê por onde falar com a comissão, com o contato do Edital, e pode alterar.
3. **Given** uma falha, em que não há resposta, **Then** nada se pergunta.
4. **Given** o painel sem script, **Then** a avaliação funciona do mesmo jeito.
5. **Given** outra sessão, **When** tenta avaliar a resposta de alguém, **Then** nada se grava.

### Edge Cases

- **Avaliar enquanto outra pergunta espera resposta**: as duas coisas acontecem, e uma não apaga a outra na tela.
- **O assistente é encerrado no meio da conversa**: avaliar leva ao aviso de encerrado, como os outros envios.
- **"Nova conversa" noutra aba**: avaliar a conversa antiga não marca a nova.
- **Valor ou resposta forjados**: nada se grava, e a página volta como estava.
- **Edital com mais de um contato, ou com contato que não é e-mail**: o Não mostra todos os contatos, como o rodapé do painel.

## Requirements

### A origem

- **FR-16100**: A troca feita na página pública da seleção, livre ou sugerida, MUST ser gravada com origem própria (`PAGINA`).
- **FR-16101**: As trocas da tela técnica e do protótipo da gestão MUST continuar com a origem do piloto; as da avaliação e do Experimentar, com as delas.
- **FR-16102**: Os envios comuns do painel MUST receber a origem de quem os chama, sem valor padrão.
- **FR-16103**: A exclusão dos registros do piloto MUST alcançar só as origens do piloto, nomeadas uma a uma, e origem nova MUST ficar de fora até que alguém a inclua.
- **FR-16104**: A exportação das conversas do piloto MUST NOT trazer troca da página pública.
- **FR-16105**: O que já foi gravado MUST ficar com a origem que tem.

### A avaliação

- **FR-16106**: Cada resposta mostrada na página pública MUST oferecer a avaliação, e a falha MUST NOT oferecer.
- **FR-16107**: A avaliação MUST ser opcional e alterável, e MUST NOT ter comentário.
- **FR-16108**: Avaliar MUST gravar só o Sim ou o Não na própria troca, sem identidade e sem instante próprio.
- **FR-16109**: Só a sessão da conversa MUST poder avaliar a resposta. Resposta alheia, inexistente ou que não foi mostrada MUST NOT ser gravada.
- **FR-16110**: Valor diferente de Sim e Não MUST NOT ser gravado.
- **FR-16111**: Avaliar MUST NOT chamar o modelo, contar turno ou mudar o histórico que o modelo lê.
- **FR-16112**: O Não MUST mostrar o canal de contato que o Edital declara, o mesmo do rodapé do painel.
- **FR-16113**: Avaliar MUST funcionar sem script.
- **FR-16114**: O protótipo da gestão e o Experimentar MUST NOT oferecer a avaliação.

### A experiência

- **UX-4800**: A pergunta e os dois botões MUST caber numa linha a 375 px, abaixo da resposta. Com fonte mais larga ou ampliada, a pergunta MAY quebrar, e os dois botões MUST continuar juntos ao lado dela.
- **UX-4801**: Respondida, a avaliação MUST dar lugar a uma frase curta; o Sim MUST NOT ocupar mais de uma linha a 375 px.
- **UX-4802**: Com script, avaliar MUST NOT levar a conversa ao fim, mostrar a espera do modelo nem apagar o que a pessoa digitou.
- **UX-4803**: Os botões MUST ter pelo menos 24 px de altura e distância para o toque, foco visível e o nome da resposta a que se referem para o leitor de tela.
- **UX-4804**: Se o envio falhar, o painel MUST dizer que a avaliação não foi registrada, e MUST deixar tentar de novo.

## Success Criteria

- **SC-9100**: Contar as trocas da página pública de um Edital não inclui nenhuma do piloto, da avaliação ou do Experimentar.
- **SC-9101**: A exclusão do piloto, rodada sobre as quatro origens, deixa intactas as da página e as do Experimentar.
- **SC-9102**: Uma pessoa avalia com um toque, e muda de ideia com dois.
- **SC-9103**: A avaliação de uma sessão nunca altera a troca de outra.
- **SC-9104**: O percurso Sim, alterar para Não e continuar perguntando passa num navegador de verdade, a 375 px e em tela larga.
