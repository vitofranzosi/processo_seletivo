# Decisões — Apoio ao atendimento

## D-001 — No app `apoio`, com as telas da gestão

As rotas entram por `include` no espaço de nomes da gestão, como as da central de captação. O app lê os outros, e nenhum lê os registros dele.

## D-002 — O alcance é a inscrição na unidade

A conta do candidato não tem unidade; a inscrição tem. Quem não tem inscrição em lugar nenhum se acha só pelo e-mail inteiro, porque é o caso de quem entrou e não começou. **A exceção é o CPF de alguém da unidade**: quem entra com um segundo e-mail cria outra conta, sem inscrição, e a página dela dizia só "não começou nenhuma inscrição". Como o CPF já é o de uma pessoa que a unidade alcança, a outra conta não conta nada novo; a que tem inscrição noutra unidade continua sem ser mencionada. Quem só tem inscrição noutra unidade é inexistente, por
qualquer dado: dizer "é de outra unidade" já contaria algo.

## D-003 — O termo fica na sessão

A busca é um `POST` que guarda o termo na sessão e volta por redirecionamento. No endereço, nome e CPF ficariam no histórico do navegador e no registro do proxy.

## D-004 — O endereço sem conta se abre pelo pedido

A página dele leva o identificador de um pedido ou de uma tentativa, e nunca o endereço.

## D-005 — O impedimento é a última notícia de cada e-mail

Para cada endereço da conta, compara-se a última resposta do correio com o último código usado. Só há impedimento provável quando todos os endereços terminam em recusa. Falha temporária ou conexão que não abriu é dita como dúvida, e não
como impedimento: o problema é do serviço. A recusa do remetente ou do conteúdo também é dúvida: só a do destinatário fala da caixa da pessoa.

## D-006 — As mesmas regras do portal, chamadas, e não copiadas

`fechamento_do_rascunho`, `admissao` do cancelamento e da renúncia, `objetos_recorriveis`, `visiveis_ao_candidato` e `apurar` do requerimento respondem aqui o que respondem lá. A página só escreve a frase.

## D-007 — A linha do tempo lê a trilha por ator

Todo ato do candidato leva o identificador dele como ator. Um índice por ator e instante torna isso uma consulta só, em vez de uma por tipo de objeto.

## D-008 — A equipe pela derivação de Minhas atividades

`atividades.ler` recebe um ator, e aqui recebe o da pessoa consultada, montado dos papéis vigentes dela. É leitura: nenhum ato passa por ele, e nenhuma sessão é aberta em nome dela.

## D-009 — Reenviar é do Gestor

O papel de apoio é de leitura. O Gestor já avisa candidatos, e reenviar é da mesma natureza. O comando é o da `181`, com a trava e a regra de não repetir o que foi aceito.
