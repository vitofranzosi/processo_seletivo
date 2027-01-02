# Decisões da 288

O inventário tem 58 decisões, frase por frase. Aqui ficam as que custam mais a desfazer.

## Leituras independentes

Um leitor sem histórico criticou as telas de hoje, e outro procurou na versão enxuta o que a pessoa deixaria de saber. O segundo derrubou sete cortes, que voltaram mais curtos:

| Cortado | O dano | Como ficou |
|---|---|---|
| Enviar não garante a vaga | Quem é do sorteio se acha matriculado | "Isso ainda não garante a vaga." |
| Na próxima tela você confere e envia | Quem lê "Salvo" para ali | "O envio é na próxima tela." |
| A escolha decide os documentos | O cotista descobre no fim o documento a mais | "Os documentos pedidos dependem desta escolha." |
| Ainda não guardado | A exceção ao "fica salvo" some | "Telefone incompleto. Ainda não salvo." |
| A instrução do Edital, depois de anexado | Quem volta para conferir não acha a regra | Gaveta "O que o Edital pede" |
| Os avisos vão ao e-mail principal | A pessoa passa a olhar só o segundo | "Serve para entrar; os avisos vão para o principal." |
| O assunto na gaveta do nome social | Fora de contexto, "O que muda" não diz nada | "O que muda com o nome social" |

## A terceira leitura, nas telas prontas

Um leitor viu as telas da implementação, com os estados raros. Dele vieram quatro mudanças: o documento que vale pontos não se recolhe; "Corrigir" ao lado de "Seus dados"; a revisão fechada sem "Editar"; e "Releia as regras" no lugar de "Leia o que mudou", que prometia uma lista que a tela não tem. Não entrou o pedido de dizer, junto de "Documentos completos", que falta o telefone: a página não sabe o que se digitou depois de aberta, e o botão já leva ao campo vazio.

## D-001 — O Decreto pede destaque, e não citação

O art. 3º do Decreto nº 8.727/2016 pede o campo "nome social" em destaque nos formulários, acompanhado do nome civil. Nenhum artigo pede que o formulário o cite. Lido no Planalto em 01/01/2027.

## D-002 — "Código enviado para…" no lugar da frase condicional

"Se este endereço puder ser utilizado, enviaremos um código" saía junto de "Enviado para…", e as duas se contradiziam. Fica uma, igual para todo endereço, exista ou não conta: é o que protege quem tem cadastro (`010`, FR-020). Falhando o correio, ela já dizia "Enviado para", e a saída é a mesma: conferir o e-mail, o spam e pedir outro.

## D-003 — O prazo viaja com o bloco dos documentos

A caixa da situação volta do servidor a cada arquivo anexado. Sem a seleção no contexto, o prazo sumia dela depois do primeiro. O caso está em `test_inscricao_enxuta.py`.

## D-004 — A concorrência que falta entra na revisão

Quem chegava à revisão sem escolher via o formulário de envio, e só a recusa dizia o que faltava. Achado no protótipo. A recusa continua a ser do comando; a tela a antecipa, como já fazia com o grupo.

## D-005 — O pendente perde a marca vazia

O círculo vazio ao lado do documento se confundia com um botão de opção, e a pergunta da concorrência fica logo acima. A contagem e os botões dizem que ele falta, sem depender de cor.

## Medida

Palavras visíveis, sem nome, valor nem texto do Edital, e altura a 375 por 812. O roteiro é o mesmo antes e depois, com os mesmos toques. A tabela está em [rastreabilidade.md](rastreabilidade.md).
