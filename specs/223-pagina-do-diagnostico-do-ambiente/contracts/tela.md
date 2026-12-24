# Contrato — a página "Diagnóstico do ambiente"

O que a página mostra, em que ordem, e o que cada rota responde. O insumo visual é o
[protótipo revisto](../../../doc/auditoria-prontidao-para-producao-2026-12-24/prototipo/diagnostico-do-ambiente.html);
onde este contrato difere dele, vale o contrato (D-015).

## 1. As rotas

Todas sob `/gestao/`, na app `interface`, ao lado de `administracao-de-unidades` e de
`administracao-do-assistente`.

| Método | Rota | Nome | O que faz |
|---|---|---|---|
| GET | `administracao-do-ambiente` | `interface:diagnostico-do-ambiente` | A página. Só lê (FR-12506) |
| POST | `administracao-do-ambiente/verificar` | `interface:diagnostico-do-ambiente-verificar` | Pede a verificação completa (FR-12525) |
| GET | `administracao-do-ambiente/mensagem-de-teste` | `interface:diagnostico-do-ambiente-mensagem` | A confirmação da mensagem de teste (FR-12541) |
| POST | `administracao-do-ambiente/mensagem-de-teste` | o mesmo | Envia (FR-12542) |
| POST | `administracao-do-ambiente/mensagens-de-teste/<uuid>/recebimento` | `interface:diagnostico-do-ambiente-recebimento` | Informa o recebimento (FR-12547) |
| POST | `administracao-do-ambiente/relatorio` | `interface:diagnostico-do-ambiente-relatorio` | Gera e devolve o relatório (FR-12551) |

**Toda rota**, nesta ordem e antes de ler qualquer coisa: o ator da sessão, ou o pedido de
identificação; a permissão com o escopo institucional, no caso de uso (FR-12502); e a recusa da
sessão de demonstração (FR-12503). É a ordem de `interface/habilitacao_do_assistente.py`.

**Todo POST** responde com redirecionamento para a página, com a resposta do gesto (UX-3808), salvo
o do relatório, que devolve o arquivo, e as recusas, que redesenham a tela de origem com o motivo.

## 2. As recusas

| Código | Quando | Resposta |
|---|---|---|
| a recusa de autorização das páginas vizinhas | sem a permissão, ou com ela fora do escopo institucional | a mesma das vizinhas, sem conteúdo (FR-12505) |
| `diagnostico_so_entrada_institucional` | sessão de demonstração | 403, com a frase "O diagnóstico do ambiente é da entrada institucional; a demonstração não o alcança." |
| `verificacao_em_intervalo` | pedido a menos de 5 minutos do anterior | a página, com "A última verificação pedida foi às HH:MM. A próxima pode ser pedida a partir das HH:MM." (FR-12527) |
| `verificacao_em_curso` | a trava de execução única está tomada | a página, com "Há uma verificação em curso. O resultado aparece aqui quando ela terminar." (FR-12528) |
| `verificacao_impossivel` | a execução não pôde rodar | a página, com o motivo, e o resultado anterior marcado como anterior (FR-12530) |
| `mensagem_sem_destinatario` | a pessoa não tem e-mail na entrada institucional | a confirmação, sem botão de enviar (FR-12538) |
| `correio_nao_entrega` | o correio do ambiente não entrega mensagem | a confirmação, sem botão de enviar (FR-12539) |
| `limite_de_mensagens_de_teste` | três na última hora | a confirmação, sem botão, com a hora da próxima (FR-12540) |
| `recebimento_de_outra_pessoa` | quem informa não é quem pediu | 403 (FR-12547) |
| `mensagem_nao_aceita` | recebimento de mensagem que o servidor não aceitou | a página, com o motivo |
| `mensagem_fora_da_validade` | recebimento de mensagem com mais de 7 dias | a página, com o motivo |
| mensagem inexistente | identificador que não existe | 404, com linha no inventário de negativas |

## 3. A página, de cima para baixo

A ordem é fixa. Os textos entre aspas são os da tela; os valores são ilustrativos.

### 3.1 Título

"Diagnóstico do ambiente". Subtítulo: "O que o sistema consegue verificar sobre o próprio ambiente,
e o que cada verificação prova. Nada aqui cria Edital, inscrição ou publicação, e nenhuma mensagem
vai a candidato."

### 3.2 A resposta do gesto

Quando a página chega de um gesto, uma linha anunciada (UX-3808):

| Gesto | Texto |
|---|---|
| verificação concluída | "Verificação completa concluída às HH:MM, em N segundos." |
| mensagem aceita | "O servidor de correio aceitou a mensagem de teste. Quando ela chegar, informe o recebimento." |
| mensagem não aceita | "O servidor de correio não aceitou a mensagem de teste: [classe da recusa]." |
| recebimento informado | "Recebimento registrado." |

### 3.3 O veredito

Um bloco, com o papel de estado (UX-3800). O título é o veredito pelo nome da `222`:

| Veredito | Título | O que o bloco nomeia (FR-12512) |
|---|---|---|
| pronto | "Ambiente pronto" | nada |
| pronto com ressalvas | "Ambiente pronto, com ressalvas" | cada ressalva, pelo nome da verificação e a evidência |
| não comprovado | "Prontidão não comprovada" | cada verificação crítica sem evidência |
| comprometido | "Ambiente comprometido" | cada verificação crítica em falha, e depois cada crítica sem evidência |

- Com verificação crítica em falha, a última frase do bloco é "As N verificações operacionais não
  mudam esse resultado." (FR-12513)
- Sem execução registrada: "Prontidão não comprovada", com "Nenhuma verificação foi registrada
  neste ambiente. O primeiro passo é “Verificar tudo agora”." (FR-12514, UX-3813). *Revisto na
  implementação:* a primeira redação dizia "Peça a verificação completa", e nas telas da gestão
  "peça" é de pedir a alguém com a permissão (`FR-486` da `032`); aqui é um botão da própria pessoa.
- Fora de produção, logo abaixo: "Este ambiente não é de produção. O veredito não vale como
  prontidão de produção." (FR-12510)
- Com o degrau três ou quatro em falha, logo abaixo: "Fora do veredito: [o degrau e a evidência]."
  (FR-12536)

A lista do que pesa vem da consolidação da `222` (FR-12507, D-003). O template não filtra.

### 3.4 A identificação

Lista de definição, com rótulo e valor (FR-12509):

| Rótulo | Valor |
|---|---|
| Ambiente | "Produção — selecao.exemplo.ifes.edu.br" |
| Versão | o identificador e "construída em DD/MM/AAAA às HH:MM"; ou "não verificada", com o motivo (FR-12511) |
| Verificação contínua | o instante e a idade; "O servidor a repete a cada 5 minutos." |
| Verificação completa | o instante e quem a originou: o nome da pessoa, "servidor" ou "comando" |

### 3.5 As capacidades

Título: "O que o GPS consegue fazer agora". Uma lista de oito cartões, na ordem da `222`
(FR-12515, UX-3802): Inscrição de candidatos; Acesso da equipe institucional; Submissão de
documentos; Avaliação e classificação; Geração de publicações; Convocação e notificações;
Formalização; Recuperação de dados.

Cada cartão: o nome; a situação, escrita — "Operacional", "Atenção", "Comprometida" ou "Não
comprovada" —; e, fora de operacional, "Determinada por:" e o nome de **cada** verificação que a
determina, cada um como ligação para a linha dela (FR-12517).

*Revisto na implementação, em 24/12/2026.* A primeira redação mostrava o "o que depende disso" da
primeira verificação e "e mais N". Na tela, o texto do catálogo é condicional — "com o certificado
vencido, o navegador recusa o endereço" — e, num cartão "não comprovada", lia-se como se o
certificado estivesse vencido. O nome da verificação não afirma nada além do que se sabe, e a
`FR-12517` pede a ligação para a linha de cada uma, e não só da primeira.

Logo abaixo, sempre (FR-12516): "A situação representa a evidência técnica disponível, e não a
certificação de um fluxo funcional completo. Um certame inteiro se ensaia em homologação."

### 3.6 Os gestos

- O botão "Verificar tudo agora", num formulário de POST, com a nota: "Verificar tudo não envia
  mensagem nem grava dado de certame. Consulta o correio, o diretório e os documentos guardados, e
  leva até 30 segundos." (FR-12526, UX-3809)
- O botão "Baixar o relatório em PDF", num formulário de POST.

### 3.7 A contagem

Uma linha de texto: "26 verificações: 18 operacionais, 3 de atenção, 1 em falha, 2 não verificadas
e 2 que não se aplicam." (FR-12513)

### 3.8 O detalhe, por grupo

Os grupos, na ordem da saída do comando da `222` (FR-12518, D-015): Ambiente; Banco de dados;
Documentos e arquivos; Correio; Entrada da equipe; Rotinas agendadas; Sorteio. A Infraestrutura vem
depois, em seção própria.

Cada grupo é uma tabela, dentro da caixa rolável da gestão, com nome acessível (UX-3814):

| Coluna | O que traz |
|---|---|
| Verificação | o nome; a marca "crítica", quando é (UX-3803); o âncora que os cartões e o veredito usam |
| Situação | uma das seis, escrita (FR-12521, UX-3801) |
| O que foi verificado | a evidência; e, fora de operacional e de "não se aplica", "O que depende disso", "O que fazer" e "Quem responde" (FR-12520, UX-3804) |
| Quando | o instante do resultado; no vencido, "último resultado em DD/MM, HH:MM" |

Dentro do grupo, a ordem é a da `222`: falha; "não verificado" e "não configurado"; atenção; o
resto.

### 3.9 O grupo do correio: os cinco degraus

Título do grupo: "Correio". Antes da lista: "A comunicação por e-mail tem cinco degraus. Um degrau
não prova o seguinte." (FR-12533, UX-3806)

Uma lista numerada:

| # | Degrau | De onde vem | O que mostra |
|---|---|---|---|
| 1 | Configurado | a verificação da configuração do correio, da `222` | o resultado dela |
| 2 | Conexão e autenticação | a verificação da conexão e da conta, da `222` | o resultado dela |
| 3 | Mensagem aceita pelo servidor | a mensagem de teste mais recente e válida | a situação do [data-model](../data-model.md), §2; a data; "Aceita pelo servidor não é entregue."; e a ligação "Enviar mensagem de teste" |
| 4 | Recebimento confirmado | o recebimento informado | a situação; quem informou; "A caixa institucional não prova a entrega a outros provedores."; e, para quem pediu, as três respostas |
| 5 | Entrada do candidato concluída | a verificação da entrada dos candidatos, da `222` | o resultado dela, com os números separados |

Abaixo dos degraus três e quatro: "Estes dois degraus dependem de um gesto de pessoa e não entram
no veredito." (FR-12536)

**O recebimento**, no degrau quatro, só para quem pediu a mensagem e enquanto ela vale (FR-12547):
três botões, num formulário de POST — "Chegou à caixa de entrada", "Chegou ao lixo eletrônico" e
"Não chegou". Para as outras pessoas: "Aguarda o recebimento de quem pediu."

Depois da lista, a tabela do grupo com a linha da fila dos avisos.

### 3.10 A infraestrutura

Título: "Infraestrutura". Antes da tabela, o aviso de origem (FR-12523, UX-3805): "Fornecido pela
infraestrutura. O GPS só lê estas evidências: ele não executa backup, não restaura e não consulta
nada fora dele. Sem evidência confiável, a situação é 'não verificado'."

A tabela tem as colunas Evidência, Situação, O que foi informado e Quem responde. As quatro linhas
são as da `222`. Nenhuma ação é oferecida (FR-12524).

### 3.11 O que esta página não verifica

Uma lista (FR-12522): a entrega de e-mail a todo provedor, e não ao lixo eletrônico; o
comportamento no último dia de inscrições; o tamanho máximo de envio que o servidor web aceita; e um
certame inteiro, que se ensaia em homologação, com a mesma versão.

### 3.12 O histórico

Título: "Histórico". Uma tabela com Quando, O que, Quem e Resultado (FR-12557, FR-12558):

| Espécie | O que | Quem | Resultado |
|---|---|---|---|
| verificação completa | "Verificação completa" | o nome, ou "comando" | o veredito |
| mudança da contínua | "Verificação contínua: mudou de veredito" | "servidor" | "De [anterior] para [novo]" |
| mensagem de teste | "Mensagem de teste" | o nome | "Aceita pelo servidor" ou "Não aceita: [classe]" |
| recebimento | "Recebimento da mensagem de teste" | o nome | a resposta |

Vazio: "Nenhuma verificação completa nem mensagem de teste nos últimos 90 dias." (UX-3813)

## 4. A 375 px

- A página não rola na horizontal (UX-3810).
- O veredito, a identificação, os cartões, os gestos, os degraus e o que a página não verifica são
  blocos e listas: quebram linha, e não rolam.
- As tabelas de detalhe, a da infraestrutura e a do histórico rolam dentro da caixa.
- Os cartões das capacidades ficam um por linha; a 1024 px, dois; acima, quatro.

## 5. O que a página não tem

- Campo de texto, fora os que não existem: nenhum endereço, nenhum motivo, nenhum filtro.
- Estilo ou script embutido (UX-3811). A página funciona sem script (D-009).
- Atualização automática. Quem quer o estado de agora recarrega, ou pede a verificação.
