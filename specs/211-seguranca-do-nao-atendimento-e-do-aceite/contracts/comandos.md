# Contratos dos comandos

## Lote do não atendimento

`registrar_nao_atendimento_dos_vencidos` mantém a assinatura. Mudam a prévia e a ordem interna:

1. trava do Processo (já existe);
2. leitura do recorte e trava das inscrições vencidas, em ordem de identificador (FR-11514);
3. releitura das situações, partição e conferência da assinatura;
4. um desfecho por pessoa e uma apuração seguinte, como hoje.

A prévia devolve, além do que já devolve:

```text
linhas[]: … + pedido { obrigatorios, requerimento: nao_pedido | ausente | rascunho }
fora:     … + { enviou, naComissao, atendida, semExigencia, listaIncompleta }
decidir[]: convocações vencidas fora do lote, com a razão, para os links
```

## Recusas

| Código | Quando | HTTP | Frase |
|---|---|---|---|
| `alcance_mudou` (existe) | a situação de alguém mudou | 409 | a de hoje |
| `nenhuma_convocacao_vencida` (existe) | ninguém no alcance | 409 | "Não há convocação vencida sem nenhum envio neste recorte." |
| `requerimento_nao_enviado` | aceite ou regularização sem o requerimento exigido | 409 | "Para registrar este desfecho, o Requerimento de Matrícula precisa estar enviado, e esta pessoa ainda não o enviou." + ", só o começou" quando for rascunho. Vencido o prazo: "O prazo de envio terminou: para reabri-lo, corrija esta convocação." |
| `nao_atendimento_com_resposta` | não atendimento individual de quem enviou algo, está à espera da comissão ou já satisfez tudo | 409 | ver abaixo |
| `declaracao_dos_outros_canais` | não atendimento individual sem a marca, com nada exigido pelo sistema ou lista incompleta | 409 | "O GPS nada registra que esta pessoa devesse enviar por aqui. Confirme que verificou os outros canais." |

Frases de `nao_atendimento_com_resposta`:

- enviou: "Esta pessoa respondeu à convocação: enviou documento ou requerimento. Não atendimento é a falta de
  resposta. Confira o que chegou e registre o aceite, ou o indeferimento com o fundamento."
- à espera da comissão: "Há exigência desta pessoa à espera da comissão: documento por conferir, ou
  condição por verificar. Resolva na conferência antes de decidir."
- atendida: "Esta pessoa já satisfez tudo o que foi exigido pelo sistema."

Ordem das guardas do aceite: compatibilidade; lista incompleta; documentos; **requerimento**; ciência das
inaplicabilidades; as da `208`. Nenhuma recusa grava desfecho, efeito, resultado nem trilha de sucesso.

## Inventário

```bash
uv run python manage.py inventariar_desfechos_sem_lastro
```

Só lê. Saída, uma linha por caso, dois grupos e as contagens:

```text
Aceite sem Requerimento enviado
Edital 42/2026 · inscrição INS-2026-0031 · aceite · 21/12/2026 · requerimento em rascunho
Total: 1.
Não atendimento de quem enviou algo
Edital 42/2026 · inscrição INS-2026-0007 · 21/12/2026 · 5 documentos, requerimento enviado
Total: 1.
```

Exclui Processo encerrado ou cancelado e desfecho sucedido. Sem nome, CPF nem e-mail.
