# Contrato das telas — Validade do processo seletivo

As dez superfícies pedidas pelo usuário em 15/12/2026, em propostas de estrutura. São wireframes, e
não pixel. Usam só componentes que já existem:

- o `fieldset` de seção da tela Conteúdo;
- a lista "rótulo: valor" (`dl`) da página do Edital;
- o bloco de conferência do ato irreversível (`152`);
- a recusa com caminho (`caminho_da_recusa`);
- a lista de documentos do portal.

O estilo vai para arquivo, por causa da CSP. Toda classe nova ganha regra na folha da área.

## 1. Composição — etapa Conteúdo, seção "Prazo de validade"

A seção ganha, **antes** da caixa de texto, um grupo de rádios. A prévia é a "norma acrescentada" que
a tela já mostra ao lado de cada seção (T-003).

```text
┌ Prazo de validade ─────────────────────────────────────────────────────────┐
│ Validade do processo seletivo                                               │
│  (•) Não estruturada — o Edital trata da validade só no texto abaixo        │
│  ( ) Contada da publicação do resultado final                               │
│  ( ) Contada da publicação da homologação do resultado final                │
│                                                                             │
│  [quando contada]                                                           │
│  Prazo        [ 2 ] [ anos ▾ ]                                              │
│  Prorrogação  ( ) Não prevista no Edital                                    │
│               ( ) Uma única vez, por igual período                          │
│               ( ) Por igual período, sem número de vezes declarado          │
│                                                                             │
│  Como sai no Edital                                                         │
│  ▏O prazo de validade deste processo seletivo é de 2 (dois) anos, contado   │
│  ▏a partir da data de publicação da homologação do resultado final,         │
│  ▏podendo ser prorrogado uma única vez, por igual período.                  │
│                                                                             │
│  Informações complementares sobre a validade (não repita o prazo)           │
│  [ conforme artigo 14 da Portaria Capes nº 309, de 27/09/2024.            ] │
└─────────────────────────────────────────────────────────────────────────────┘
```

- **Divulgação progressiva**: os campos de prazo e prorrogação ficam dentro de um bloco que o
  JavaScript da etapa mostra só na forma contada. Sem JavaScript, os campos aparecem sempre, e a forma
  "Não estruturada" ignora o que vier deles.
- **A prévia é a do servidor**: ela se atualiza ao gravar a etapa, como a de toda norma acrescentada.
  Não há cópia da redação em JavaScript, para não haver duas fontes.
- **Com a regra**, o rótulo da caixa de texto muda para "Informações complementares sobre a validade
  (não repita o prazo)".

## 2. Revisão

No grupo "O que este Edital declara", um item:

```text
Validade do processo seletivo
  Regra          2 anos, a partir da publicação da homologação do resultado final
  Prorrogação    Uma única vez, por igual período
  Como sai       "O prazo de validade deste processo seletivo é de …"
  Complemento    "conforme artigo 14 da Portaria Capes nº 309…"
```

A advertência `COMPLEMENTO_DA_VALIDADE_REPETE_PRAZO` aparece entre as advertências, com o link para a
seção. Sem regra: *"Validade: não estruturada (o Edital trata dela só no texto)"*.

## 3. Registrar início da validade

Rota `interface:inicio-da-validade` (GET mostra, POST registra).

```text
Registrar início da validade — Edital 90/2026
A regra publicada: 2 anos, contados da publicação da homologação do resultado final.

Fundamento
 (•) Uma publicação do GPS
     ( ) Resultado definitivo · Perfil Tutor · Ampla concorrência · 15/03/2027
     (•) Resultado definitivo · Perfil Tutor · PPIQ · 18/03/2027   ← sugerida: a mais recente
 ( ) Um ato institucional externo
     Identificação [ Portaria 123/2027 – homologação ]  Data [ __/__/____ ]
     Referência    [ SEI 23000.000000/2027-00 ]

Resultado
  Início da validade   18/03/2027
  Término da validade  18/03/2029
  Prorrogação          uma única vez, por igual período (até 18/03/2031)

Motivo (obrigatório na correção) [ …………… ]
                                              [Registrar início da validade]
```

- **A sugestão diz por quê**: *"Sugerimos a publicação definitiva mais recente, porque o início conta
  da publicação que completa o resultado final. Confira se é este o fato que o Edital nomeia."*
- **Nunca "homologação"** como nome do ato (UX-1104).
- **Na correção**, o título é "Corrigir o início da validade", o motivo é obrigatório e a conferência
  mostra o início anterior.

## 4. Situação da validade — página do Edital (Centro)

Logo depois de "Situação administrativa", um bloco `dl`, e não um cartão novo.

```text
Situação administrativa   Encerrado · Processo ativo

Validade do processo seletivo
  Situação             Vigente · faltam 45 dias
  Início da validade   18/03/2027 · resultado definitivo de 18/03/2027
  Término da validade  18/03/2029
  Prorrogação          Prevista uma única vez, por igual período · nenhuma usada
  Limite potencial     18/03/2031, se prorrogada
  [Registrar prorrogação]  [Corrigir o início]  [Ver histórico]
```

| Condição | O que o bloco diz |
|---|---|
| não estruturada | *"Não estruturada no GPS. Consulte o item Prazo de validade do Edital."*, sem ações |
| aguardando resultado | *"Começa a contar da publicação do resultado final (2 anos)."* |
| início pendente | *"Resultado definitivo publicado. Registre o início da validade para continuar convocando."* com [Registrar início da validade] |
| vigente | como acima |
| expirada | *"Expirou em 18/03/2029. Novas convocações não são possíveis; o que já foi convocado segue o prazo de cada chamada."* |
| `UNSPECIFIED_TIMES` com uma usada | *"Prorrogada uma vez. O Edital não diz quantas vezes; outra prorrogação depende de definição institucional."* |

## 5. Registrar prorrogação (conferência)

```text
Registrar prorrogação da validade — Edital 90/2026
  Término vigente       18/03/2029
  Regra que autoriza    "…podendo ser prorrogado uma única vez, por igual período."
  Novo término          18/03/2031
  Prorrogações usadas   0 → 1
  Restantes depois      0
  Autoridade signatária [ Diretora-Geral do Cefor ▾ ]
  Motivo                [ ……………………………… ]

  ⚠ Este ato é publicado entre os documentos do Edital e não se desfaz.
                                                    [Registrar prorrogação]
```

Com `UNSPECIFIED_TIMES`, a linha "Restantes depois" diz *"depende de definição institucional"*.

## 6. Expiração próxima

| Onde | O que aparece |
|---|---|
| **Centro** | a linha "Situação" ganha *"faltam N dias"*, e o item vai para "O que fazer agora" quando faltam 60 dias ou menos: *"A validade termina em 18/03/2029. Prorrogue, se for o caso."* |
| **Andamento** | uma providência do Edital com `ate = término` |
| **Lista de Processos** | só se couber no orçamento (T-012): *"Validade termina em 18/03/2029"*, na faixa que já existe, sem coluna nova |

## 7. Recusa contextual de ato de provimento

A recusa usa o mesmo lugar de erro das telas de convocação e de ocupação, com o caminho:

```text
Não foi possível concluir: a validade deste processo seletivo terminou em 18/03/2029
(2 anos da homologação do resultado final, início em 18/03/2027). Nenhuma convocação nova pode
ser feita. As convocações anteriores seguem o prazo de cada chamada.

Não foi possível concluir: registre o início da validade antes de convocar neste recorte — o
resultado definitivo dele já foi publicado.  → Registrar início da validade
```

## 8. Portal público — página da seleção

Uma linha, perto do período, no `_periodo.html`, e os atos na lista de documentos.

```text
Inscrições encerradas · Seleção encerrada
Validade: até 18/03/2029 (prorrogável uma única vez, por igual período)

Documentos do Edital
  Edital nº 90/2026 (publicado em 10/10/2026)
  Prorrogação da validade nº 1 (publicada em 01/03/2029) — até 18/03/2031
```

| Condição | Linha |
|---|---|
| não estruturada | nada novo: o PDF já traz o texto, e o portal não afirma o que não sabe |
| aguardando resultado | *"Validade: 2 anos a partir da publicação do resultado final"* |
| início pendente | igual a "aguardando": o portal não expõe pendência interna |
| vigente | *"Validade: até dd/mm/aaaa"*, e *"(prorrogada em dd/mm)"* se houver |
| expirada | *"Validade encerrada em dd/mm/aaaa"* |

## 9. Edital encerrado com validade vigente

Na gestão é o bloco 4: as duas linhas, separadas. No portal, o desfecho "Seleção encerrada" vem seguido
da linha de validade vigente (FR-8946). A vitrine continua agrupando por estado administrativo, e a
página da seleção esclarece.

## 10. Expirado com atividades pendentes

No Centro, o bloco diz "Expirou em …", e "O que fazer agora" continua listando as providências
(documentos, desfechos, recursos). Nada some. A confirmação de "Encerrar Processo" ganha, por Edital
com validade vigente:

```text
Edital 90/2026 — a validade vai até 18/03/2029. Encerrar o Processo impede as convocações que ela
ainda permitiria.
```

## Vocabulário

- **Usar**: "Validade do processo seletivo", "Início da validade", "Término da validade", "Registrar
  início da validade", "Registrar prorrogação", "Prorrogação da validade".
- **Evitar**: "vigência" para a validade; "homologação" para o registro do início; "prorrogado"
  sozinho onde o prazo de inscrição também aparece (UX-1106).
