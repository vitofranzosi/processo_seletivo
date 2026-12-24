# Implementation Plan: O Requerimento de Matrícula no setor da formalização

**Branch**: `claude/auditoria-formalizacao-gps-b8fb56` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

## Summary

O Requerimento vira um documento a mais do seletor único da `117`. Um identificador fixo o representa na definição; o
seletor o lê numa consulta; e uma fonte que gera o PDF na hora ocupa o lugar do arquivo. Página, leitor, verificação, pacote,
relações, situação e registro seguem iguais.

## Technical Context

**Language/Version**: Python 3.13, Django 5.2. **Dependencies**: nenhuma nova. **Storage**: sem migration.

**Testing**: pytest contra PostgreSQL; o exemplar do PDF entra no lote do veraPDF, que só o CI confere.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| I. Linguagem ubíqua | *Requerimento de Matrícula* é o termo da `029`, do Edital e do portal |
| II. Integridade normativa | nada publicado nem declarado muda; lê-se o Requerimento enviado, que é imutável |
| III. Segurança, dados e auditoria | negado por padrão (FR-12312); três dados sensíveis fora (FR-12321); dado só no PDF (FR-12331); trilha sem valor (FR-12340); nada guardado (FR-12324) |
| IV. Regras explícitas | o predicado de acesso é o da `117`, sem exceção (FR-12330) |
| V. Simplicidade | sem tabela, sem marca no Edital, sem segundo seletor (D-001) |
| VI. Jornada demonstrável | definir, ler, baixar e exportar pela tela ([quickstart](quickstart.md)) |

Sem violação. **Reavaliado depois do desenho: o mesmo.**

## Source Code

```text
backend/processo_seletivo/
├── requerimentos/infrastructure/documento.py     # novo: o PDF, puro e determinístico
├── formalizacao/domain/nomes.py                  # o identificador, a origem, os campos de fora, as frases
├── formalizacao/application/requerimento.py      # novo: o enviado mais recente em lote, e a fonte
├── formalizacao/application/definir.py           # a opção na definição
├── formalizacao/application/conjunto.py          # o documento de cada pessoa
├── formalizacao/application/exportar.py          # o resumo do gerado; a frase das relações
├── formalizacao/application/situacao.py          # a razão da volta
├── auditoria/selectors.py                        # a trilha do Edital alcança o Requerimento aberto
└── interface/                                    # sinal, definição, pessoa, nota
```

## Desenho

**A fonte.** `exportar._ler_pessoa` e `copia_verificada` só usam `fonte.arquivo.open("rb")`. A do Requerimento responde a
isso com o PDF gerado. Não se cria interface para isso: é a forma que o arquivo já tem.

**O resumo.** `Documento.gerado` diz que não há resumo esperado. Na leitura, o calculado e o tamanho real passam a ser os
dele, e entram no conteúdo verificado, no registro e na conferência técnica (D-003).

**O tamanho antes de gerar.** O limite se confere antes de ler. Para o gerado, usa-se um valor previsto, medido e folgado.

**A leitura em lote.** Uma consulta pelos enviados das inscrições candidatas, só quando a definição o inclui (SC-5964).

**A definição.** `requisitos_do_edital` acrescenta a opção quando uma versão pede o Requerimento. Quem consulta o banco pelos
Documentos Exigidos a ignora, porque o identificador dela não é de documento.

## Riscos

| Risco | Contenção |
|---|---|
| Gerar 40 PDFs duas vezes ficar lento | medido (SC-5964) |
| Dado declarado vazar por trilha, tela ou endereço | teste com valores marcados (SC-5961) |
| O setor precisar dos três dados | uma lista num lugar só (P-1) |

## Complexity Tracking

Nenhuma violação.
