# Dados pessoais: o que a 235 guarda, para quê e até quando

Para a avaliação institucional e do encarregado de dados, antes da ativação em produção.

| Registro | O que guarda | Para quê | Prazo |
|---|---|---|---|
| **Tentativa não concluída** | instante, ato, motivo por código, identificador da pessoa, Edital, inscrição, requisito e tamanho do arquivo, identificador da requisição. No pedido de código barrado, o endereço de e-mail | responder ao titular que diz ter tentado; instruir recurso | 365 dias; 30 para endereço que nunca entrou |
| **Pedido de código** (já existia; durava até a madrugada seguinte) | endereço, finalidade, instante, se saiu, quantas vezes erraram, se foi usado | dizer se o código saiu e se a pessoa entrou | 365 dias; 30 para endereço que nunca entrou |
| **Registro de envio** | tipo da mensagem, endereço, instante, resultado, código da resposta, identificador da mensagem, pessoa e inscrição | dizer para onde a mensagem foi e se o servidor a aceitou | 365 dias; 30 para endereço que nunca entrou |
| **Eventos de conta e de documento na trilha** | qual ato, quando, quais campos mudaram, tamanho e resumo do arquivo | reconstruir o que mudou | a da trilha de auditoria, que não muda |

## O que não se guarda

O código de acesso; nome ou conteúdo de arquivo; CPF, telefone, nascimento ou qualquer valor digitado; texto de recurso; assunto e corpo da mensagem; texto da resposta do servidor de correio; endereço de rede; páginas abertas.
O resumo do código e o da origem saem do pedido na primeira limpeza depois de encerrado, como hoje.

## Necessidade

Sem estes registros, a tentativa recusada antes do prazo não se prova nem se desmente, e a pessoa que não recebeu o código fica sem resposta no dia seguinte. A auditoria de 28/12/2026 reproduziu os dois casos. Cada campo existe porque uma
pergunta real depende dele; o que não respondia a nenhuma ficou de fora.

## Quem lê

- No banco, só quem opera o servidor.
- Com o Apoio ao atendimento (`236`): o Gestor e quem receber o papel do mesmo nome, só das pessoas com inscrição na unidade, com CPF mascarado. O telefone só aparece quando a pessoa não consegue entrar e há prazo correndo. Cada consulta fica
  na Trilha da unidade, com quem abriu e quando, sem o endereço consultado.
- O papel de apoio não abre documento, não vê a ficha completa e não altera nada.

## Descarte

Automático, na limpeza diária das 03h30 (`limpar_registros_expirados`), que o diagnóstico do ambiente vigia. Prazos em `APOIO_RETENCAO_DIAS` (365) e `APOIO_RETENCAO_SEM_CONTA_DIAS` (30). Reduzir o prazo vale na limpeza seguinte, também
para o que já estava gravado.

## O que se pede ao encarregado

1. Confirmar a finalidade e os dois prazos.
2. Dizer se o aviso de privacidade do portal precisa citar estes registros.
