# Refino visual do Requerimento de Matrícula: proposta de 29/12/2026

> **Aprovada em 29/12 e implementada na [246](../../specs/246-requerimento-em-etapas/spec.md).** Este documento é a proposta, como foi avaliada. As telas prontas estão na [auditoria](../auditoria-requerimento-em-etapas-2026-12-29/LEIAME.md).

**Para ver:** abra `comparativo.html` com dois cliques. É um arquivo só, sem servidor. Ele alterna antes e depois na mesma etapa, com os mesmos dados e na mesma tela.

As duas versões partem do HTML que o sistema produziu num navegador, com a folha real do portal. O "depois" rearruma os mesmos campos e acrescenta uma folha própria, que está dentro do arquivo. Os dados são fictícios.

## O que estava errado

1. **A sobra não tinha motivo.** Os campos paravam em dois terços do painel, cada etapa num ponto diferente.
2. **Tudo pesava igual.** Título da etapa com 19 px, rótulo com 16 px, os dois em negrito, e nenhum nível entre eles.
3. **Dois assuntos viravam uma lista**, principalmente em renda e atendimento.
4. **A barra ficava toda verde antes do envio**, e "ainda não foi enviado" aparecia em verde, com sinal de feito.
5. **Município e estado pareciam campos**, mas não se podia mudá-los.
6. **O cabeçalho repetido ocupava cinco linhas** em cada etapa.

## A ideia

**Uma composição só, nas quatro etapas:** à esquerda, do que se trata; à direita, o que se responde. A largura continua a do GPS. O botão fica no pé do painel, na linha dos campos. No celular, tudo se empilha, e o painel vai de borda a borda, com 32 px a mais para escrever.

São quatro tamanhos de texto: etapa, assunto, rótulo e ajuda.

## O que foi medido

Altura da página, em pixels, depois da convocação:

| Etapa | Computador, antes | Depois | Celular, antes | Depois |
|---|---|---|---|---|
| Dados pessoais, ao abrir | 1084 | 1023 | 1739 | **1891** |
| Contato, com CEP achado | 1054 | 846 | 1506 | 1326 |
| Renda e atendimento, respondida | 1028 | 952 | 1325 | **1566** |
| Conferir e enviar | 1483 | 1251 | 2086 | 2064 |

**No celular, duas etapas crescem.** Em dados pessoais, pelos títulos dos assuntos. Em renda, porque as faixas ficam à vista. Nas quatro, o primeiro campo aparece antes do que hoje.

Conferido por script nas 28 telas da proposta, de 320 a 2560 px: sem rolagem lateral, rótulo em todo campo e contraste mínimo de 4,5 nos textos visíveis.

## Onde a proposta diverge da crítica recebida

- **A conta da renda não se esconde inteira.** Quem soma e não divide declara uma faixa errada. A frase que ensina fica à vista, e só o exemplo se recolhe.
- **A frase do atendimento continua dizendo que não é a cota.** Dizer só que "não interfere na classificação" deixaria alguém achar que pediu a cota ali.
- **As faixas são opções à vista, e não uma lista que se abre.** “Prefiro não declarar” fica separada, porque não é uma faixa.
- **"Conferir respostas", e não "Revisar dados".** Na inscrição já existe uma etapa chamada Revisão.
- **Sem seta nos botões.** Não ajuda a decidir nada.

## Leitura a frio

Um agente sem contexto comparou as quatro etapas, com as versões sem nome. Preferiu a proposta em todas, com empate em dados pessoais no celular. **Não substitui pessoas.** O que ele apontou e foi corrigido:

- a frase da renda não citava quem não tem renda;
- o município não dizia o que fazer se a cidade estivesse errada;
- o bairro vinha antes da rua;
- "Prefiro não declarar" parecia mais uma faixa;
- o campo do telefone era largo demais, e três elementos estavam fora da linha.

O que não segui: pôr as faixas numa coluna só, que aumentaria a página no computador, e juntar *Salvar e sair* ao *Continuar*, porque a distância evita sair sem querer.

## Os dois fluxos

O redesenho vale para a inscrição e para a convocação: a mesma página atende os dois. No comparativo anterior, a primeira imagem era a página antiga, posta ali como referência. Na inscrição, as partes continuam sem número, porque a contagem numerada é a da própria inscrição.

## O que a implementação pediria

| Parte | O que muda |
|---|---|
| Templates das partes e do progresso | A ordem dos blocos e os títulos dos assuntos |
| Folha do portal | As regras da proposta, todas dentro da página do Requerimento |
| Renda | Lista vira opções. O nome e os valores gravados são os mesmos |
| Conferência | O endereço passa a sair montado, e o que falta aparece no lugar dele |
| Scripts | O do CEP passa a trocar campo por texto, e volta a mostrar os campos quando o CEP não é achado |
| Regras, banco, obrigatoriedade, PDF, planilha | Nada |

A página de quem já enviou e a de atualização usam a mesma leitura da conferência e acompanharam na implementação, sem protótipo próprio. Também falta conferir com leitor de tela e no Firefox e no Safari.
