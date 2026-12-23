# Contrato das telas (215)

## Os campos da conferência

| Campo | Valor | Quando |
|---|---|---|
| `etapa` | ausente, `conferir` ou `confirmar` | sempre |
| `veiculo` | `GPS` ou `EXTERNO` | forma por publicação |
| `declaracao_do_veiculo` | o item do Edital | com `GPS` |
| `autoridade` | identificador | com `GPS`, ou por mensagem |
| `vencimento`, `evento` | o prazo de agora, editável | sempre |
| `vencimento_conferido`, `evento_conferido` | o último prazo que a página mostrou | sempre |
| `versao` | a versão do Edital que a página leu | sempre |
| `complemento`, `texto_conferido`, `chave`, `lista`, `alcance` ou `inscricao`, `especie`, `justifica_precedencia` | como hoje | sempre |

`confirmar-gps` e `confirmar-externo` deixam de existir.

## Recusas que ficam na conferência

| Código | Campo | Frase |
|---|---|---|
| `lugar_nao_informado` | o grupo do lugar | Diga onde o Edital manda publicar a convocação. |
| `veiculo_nao_declarado` | item | a do comando |
| `signatario_obrigatorio`, `autoridade_indisponivel`, `autoridade_fora_de_vigencia` | quem assina | a do comando |
| `vencimento_com_duas_origens`, `evento_do_vencimento_inexistente`, `vencimento_anterior_ao_envio` | prazo | a do comando, quando a página já tinha um prazo conferido |

Status da recusa; nada gravado; a chave não é consumida.

## Os botões

| Lugar | Uma pessoa | N titulares |
|---|---|---|
| no GPS | Convocar ‹nome› e publicar | Convocar N pessoas e publicar |
| em outro lugar | Convocar ‹nome› sem publicar | Convocar N pessoas sem publicar |
| por mensagem | Convocar ‹nome› e enviar a mensagem | Convocar N pessoas e enviar N mensagens |

Sem lugar escolhido, o rótulo é *"Convocar ‹quem›"*, e confirmar é recusado. Com um titular só, é *"Convocar 1 pessoa…"*.
Na correção: *"Corrigir a convocação e publicar"*, *"… sem publicar"* e *"… e enviar a mensagem"*.

## A ordem da página

1. Título: *"Convocar ‹nome›"* ou *"Convocar os titulares"*; a frase de que nada foi gravado.
2. Avisos: prazo curto; recusa.
3. Resumo: quem, vaga, por quê, prazo. Nos titulares, as pessoas e quem fica de fora. Os casos da FR-11904, abaixo.
4. Onde será publicada, e o que a pessoa recebe, lado a lado.
5. Ao confirmar: consequências, *Irreversível*, o botão e *Cancelar*.
