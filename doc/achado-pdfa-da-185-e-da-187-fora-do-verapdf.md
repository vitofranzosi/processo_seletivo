# Achado: os documentos da 185 e da 187 nascem PDF/A, mas o veraPDF não os confere

**Encontrado em**: 16/12/2026, na
[auditoria dos comunicados](auditoria-comunicados-2026-12-16.md) (§4.4, `COM-12`), contra a `main` em
`c10ce4bb`.

**Estado**: **corrigido em 22/12/2026**, a pedido do responsável pelo produto: os dois documentos
entraram no lote do veraPDF (exemplares `etapa` e `prorrogacao`) e na FR-8150 da `178`, por emenda. O
veraPDF os deu por conformes (PDF/A-2u) sem mudança nenhuma nos escritores. As contagens abaixo são as
de 16/12; ao regularizar, o lote já tinha treze tipos, e foi a quinze.

*Estado em 16/12/2026:* registrado. O responsável pelo produto, em 16/12/2026, decidiu investigar a
regularização com prioridade média, como trabalho técnico separado, **sem ampliar a spec dos
Comunicados** e sem presumir contagens: os números abaixo são os desta data e precisam ser medidos de
novo antes de qualquer correção.

> **Não vira escopo por estar escrito aqui.**

---

## O que se mediu

Oito módulos chamam `render_documento` (`publicacoes/infrastructure/pdf.py:6253`), que sai sempre em
PDF/A-2u. O comprovante tem duas chamadas.

| Documento | Módulo | Na FR-8150 da `178`? | No lote `EXEMPLARES`? |
|---|---|---|---|
| Resultado divulgado (017) | `divulgacao/infrastructure/documento.py:59` | sim | `resultado` |
| Publicação das inscrições (148) | `divulgacao/infrastructure/documento_das_inscricoes.py:57` | sim | `inscricoes` |
| Convocados (149) | `convocacao/infrastructure/documento.py:51` | sim | `convocados` |
| Agenda (167) | `agendamento/infrastructure/documento.py:75` | sim | `agenda` |
| Comprovante e cancelamento da inscrição | `inscricoes/infrastructure/comprovante_pdf.py:76, 278` | sim; o cancelamento, por emenda da `190` | `comprovante`, `cancelamento` |
| **Resultado da Etapa (185)** | `divulgacao/infrastructure/documento_da_etapa.py:45` | **não** | **não** |
| **Prorrogação da validade (187)** | `divulgacao/infrastructure/documento_da_validade.py:114` | **não** | **não** |

O Edital, a Retificação e os dois relatórios usam outros escritores e estão no lote. Fonte do lote:
`backend/tests/pdfa/exemplares.py:201-212`, com dez exemplares. As contagens que o protegem são
`backend/tests/pdfa/test_exemplares.py:41` e
`backend/tests/unit/publicacoes/test_conformidade_pdfa.py:66-69`
(`test_sao_os_dez_tipos_da_fr_8150`).

Os dois documentos são **gerados** em testes de integração (por exemplo,
`backend/tests/integration/divulgacao/test_prorrogacoes_concorrentes.py` e
`backend/tests/interface/test_validade_nas_superficies.py`), mas nenhum confere a conformidade
PDF/A, e o job `pdfa` do CI (`.github/workflows/backend.yml`) não os vê.

## Por que importa

- A `178` declara que o PDF do GPS é o documento oficial em PDF/A. Dois atos publicados (o resultado
  da verificação e a prorrogação da validade) ficaram fora da lista normativa e da prova automática.
  Nada indica que **não** sejam conformes: passam pelo mesmo escritor. Mas a conformidade não é
  conferida, e uma mudança em `documento_da_etapa.py` ou em `documento_da_validade.py` que quebre a
  PDF/A passaria pelo CI.
- O precedente de como regularizar existe: a `190` emendou a FR-8150 e acrescentou o exemplar
  `cancelamento` (commit `a870b9de`).

## O que uma regularização tocaria (sem decidir)

- Dois exemplares novos em `backend/tests/pdfa/exemplares.py` e as duas contagens.
- Emenda à FR-8150 da `178`, citando a `185` e a `187`.
- As menções à contagem em `AGENTS.md` (o `CLAUDE.md` é link para ele) e o comentário do job `pdfa`,
  que ainda diz "nove".
- A spec dos Comunicados, se acrescentar um tipo, mexe nas mesmas contagens. **Coordenar a ordem**
  para não haver dois PRs editando a mesma linha.
