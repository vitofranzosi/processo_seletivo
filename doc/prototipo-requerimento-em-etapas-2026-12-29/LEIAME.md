# Protótipos do Requerimento de Matrícula, 29/12/2026

> **Aprovado em 29/12 e implementado pela [246](../../specs/246-requerimento-em-etapas/spec.md)**, com duas diferenças: cada parte é uma página do servidor, e não o mesmo formulário mostrado por partes (D-001), e a calculadora de renda ficou para depois. As capturas do protótipo não vieram para o repositório; as da página real estão na [auditoria](../auditoria-requerimento-em-etapas-2026-12-29/LEIAME.md).

**Para abrir:** dê dois cliques em `prototipo.html`. É um arquivo só, funciona sem servidor e não grava nada. A barra escura no alto troca a situação, a versão e a largura; ela não faz parte do produto.

A folha de estilo do portal entra inteira e sem mudança. O que o desenho acrescenta está em `fonte/acrescimos.css`. As máscaras e o calendário são os scripts reais. Os dados são fictícios.

## Recomendação

1. **Quatro etapas, com conferência antes de enviar.** Cinco para quem tem menos de 18 anos.
2. **A largura padrão do GPS**, nas duas jornadas, sem exceção.
3. **Uma página só por dentro.** As etapas são o mesmo formulário, mostrado uma parte por vez. Sem script, ele aparece inteiro, que é a versão de página única.

## O que se comparou

Celular de 375 × 812. A página atual foi medida dentro da inscrição, que é a tela de onde saiu a queixa.

| | Atual | Página única otimizada | Em etapas |
|---|---|---|---|
| Altura | 5,5 telas | 3,1 (3,7 com o endereço aberto) | de 1,2 a 2,1 por etapa |
| Campos à vista de uma vez | 25 | 14 | 9, 2, 2 e a conferência |
| Primeiro campo | depois de uma tela inteira | na primeira tela | na primeira tela |
| Toques e respostas até enviar* | 11 | 11 | 14 |
| Quanto falta | não se vê | só rolando | "Etapa 2 de 4" |
| O que está salvo | uma frase no fim | só com "Salvar e sair" | "Salvo às 17h35", a cada etapa |
| Conferir antes de enviar | não há | não há | sim, com Editar por parte |
| Erros | texto corrido no topo | resumo com atalhos | até 5, na parte em que a pessoa está |

\* Pessoa brasileira, com nascimento e telefone já conhecidos e o CEP funcionando. **As etapas custam três toques a mais**, os de "Continuar". É o preço do progresso, do salvamento e da conferência.

## As duas larguras

Não inventei uma largura nova. Comparei as duas que o GPS já usa: a página inteira, da inscrição, e a coluna com trilho, da convocação.

| | Página inteira (inscrição) | Coluna e trilho (convocação) |
|---|---|---|
| Botão da primeira etapa, num notebook de 768 px | a 857 px | a 758 px, no limite da primeira tela |
| Progresso | faixa no alto, com número | lista ao lado |
| Conferência | quatro colunas, tudo de relance | mais longa |
| Monitor grande | centralizada, com sobra dentro do painel | puxada para a esquerda; pareceu "quase erro" a um leitor |

**Fico com a página inteira.** O ganho da coluna é de 100 px num tamanho de tela, e a perda aparece no monitor grande e na conferência. O problema nunca foi a largura da página, e sim a dos campos: agora todos se alinham em seis colunas e param na medida do conteúdo. Minha sugestão anterior, de limitar a página, não se sustentou.

## Os seis casos

| Caso | O que muda |
|---|---|
| Durante a inscrição | A faixa numerada continua sendo a da inscrição. As partes do Requerimento viram uma linha de texto sem número. A última parte se chama "Conferir e enviar", porque a inscrição já tem uma "Revisão" |
| Depois da convocação | A faixa de etapas é a do Requerimento, com o componente da inscrição |
| Voltar ao que parou | A página da convocação diz onde a pessoa parou, e "Continuar" abre ali |
| Mudar o que já enviou | Abre na conferência, sem etapas. Cada mudança mostra o valor de antes. Nada passa a valer até "Enviar atualização" |
| Menor de 18 anos | Entra a etapa do responsável. No fim, a tela diz que falta a assinatura, e não que terminou |
| Pessoa estrangeira | Some o estado, entra o país, e a cidade vira texto livre e opcional |

## O que saiu da página, e para onde foi

- **"O que já sabemos"** virou uma linha com nome e CPF. E-mail aparece no contato; concorrência e protocolo, na conferência.
- **A explicação da conta da renda** virou uma calculadora, para quem não souber a faixa.
- **O campo de atendimento** só abre para quem marca que precisa.
- **O endereço** aparece depois do CEP. CEP desconhecido abre os mesmos campos, vazios.
- **As frases de erro repetidas** viraram a marca "Falta" ao lado do rótulo. A frase completa ficou para o que precisa de explicação.

## Leitura a frio

Três agentes sem contexto, com nomes neutros e ordens diferentes. **Não substituem pessoas**: servem para achar confusão, e não para medir preferência.

- Os dois que compararam as versões acharam a de etapas a mais segura e a atual a mais provável de fazer desistir. Um achou que terminaria antes na página única.
- Um deles notou que a página atual mostrava outra pessoa e outro momento, então a comparação com ela não é igual.
- **Corrigi depois da leitura:** "Revisão" repetida na inscrição; "O que você enviou" mostrando dado ainda não enviado; "enviado" dando ideia de fim ao menor; "Corrigir" sem dizer onde; a página única contando faltas já respondidas; falta de contato para ajuda. As versões corrigidas não passaram por nova leitura.
- **Não atendi:** salvar a cada campo. A decisão é salvar ao continuar.

## Acessibilidade

Conferido por script, nas três versões e a 320, 375 e 1366 px: rótulo em todo campo, contraste mínimo de 4,5, sem rolagem lateral. A primeira etapa se preenche só pelo teclado. **Falta testar com leitor de tela.**

## Impacto técnico

| Parte | O que muda | Risco |
|---|---|---|
| Página | Os mesmos campos, com os mesmos nomes, agrupados em partes. Um script novo mostra uma por vez | médio |
| Salvar ao continuar | O salvamento que existe leva a pessoa embora da página. Passa a responder também sem sair, devolvendo a nova revisão do rascunho | médio: é o ponto que pede mais cuidado, por causa de duas abas |
| Atualizar o que já enviou | Nada muda no servidor: a página segura as mudanças e envia tudo num ato só, como hoje | baixo |
| Cidade de nascimento | Passa a vir da lista por estado que a inscrição já usa. O texto livre antigo pode não estar na lista, e precisa continuar aparecendo | baixo |
| Regras, banco, exportação | Nada. Sem migration | — |
| Specs | `029` (o que já se sabe em bloco próprio), `189` (só Guardar e Enviar gravam) e `242` (o responsável dentro da mesma página) | texto |
| Testes | As jornadas de navegador do Requerimento mudam de caminho | médio |

A branch `claude/requerimento-mais-simples` não segue. Aproveitam-se dela o erro por campo no servidor, as datas em dia/mês/ano, as máscaras e a consulta no oitavo número do CEP.

## Decisões que não são de desenho

1. **Calculadora de renda.** O GPS não guarda o salário mínimo, e o protótipo usa um valor de exemplo. Falta dizer quem atualiza o valor e quais rendas contam. Sem isso, ela fica fora e volta uma frase curta de orientação.
2. **Assinatura do responsável.** O protótipo supõe que o Edital a exige. Hoje nenhum modelo exige: depende do Cefor.
3. **Reduzir campos.** Estado civil, filiação e título de eleitor continuam porque a planilha de matrícula os pede. Tirar qualquer um é conversa com o Registro Acadêmico.

## Antes da produção

Três pessoas que nunca viram a página, no celular delas, sem ajuda.
