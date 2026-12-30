# Implementation Plan: exportar e importar Editais entre instalações (253)

**Branch**: `claude/253-exportacao-e-importacao-de-editais` | **Spec**: [spec.md](spec.md) | **Decisões**: [research.md](research.md)

## Summary

Um arquivo `.gps` leva o conteúdo publicado de um Edital, os anexos e a descrição da origem. A importação é a quarta origem de `copiar_conteudo`, com a conferência antes de gravar que a `183` já pratica. Sem migration, sem tabela, sem papel.

## Technical Context

Django sobre PostgreSQL; `zipfile` e `json` da biblioteca padrão; nenhuma dependência nova. Três chaves de limite em `base.py`, com padrão. Um script estático pequeno, para conferir e importar na mesma página.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| I — nada se exclui | Nada é excluído. Exportar não toca o Edital; importar grava em rascunho vazio |
| II — fonte única, publicação imutável | O arquivo não é guardado. O registro guarda resumos, e não conteúdo (D-006). O Edital publicado não muda |
| III — negar por padrão, minimização | `edital:elaborar` no escopo, nas duas pontas. O arquivo não leva pessoa nem execução; os indicadores são lista fechada |
| IV — o que o sistema deriva aparece antes do ato | A conferência mostra o que entra, o que não se aplica, a conversão de versão, as diferenças e o que faltará compor, antes de gravar |
| V — a solução mais simples | Uma origem a mais numa rotina que já tem três. Uma mudança em código compartilhado (D-008) |
| VI — jornada demonstrável | Tudo pela interface; nenhum comando de terminal |

## Project Structure

```text
backend/processo_seletivo/
  editais/exportacao/
    __init__.py            contrato e limites
    arquivo.py             empacotar e abrir, sem banco
    instalacao.py          recursos da instalação e diferenças
    refazer.py             o que existia depois da publicação
    retrato.py             resumos por item e a comparação
  editais/application/
    exportacao.py          exportar, conferir, importar, memória da importação
    reaproveitamento.py    _copiar_anexos recebe a origem dos bytes (D-008)
  interface/
    edital_exportado.py    telas de exportar, conferir e confirmar; leitura do que existia (D-007)
    importacao.py          reconhece o tipo do arquivo e entrega o .gps
    templates/interface/   exportar_edital.html, importar_exportado.html,
                           _conferencia_do_exportado.html; ajustes em importar.html,
                           compor_base.html, compor_revisao.html e na página do Edital
    static/interface/      importar-arquivo.js; regras em telas/importacao.css
backend/tests/
  unit/editais/test_arquivo_exportado.py, test_instalacao.py, test_retrato.py
  integration/editais/test_exportacao.py, test_exportacao_nos_modelos.py,
                      test_exportacao_certame.py
  interface/test_edital_exportado.py
  navegador/test_jornada_do_edital_exportado.py
```

## Riscos

| Risco | Tratamento |
|---|---|
| Regressão nas três origens que usam `_copiar_anexos` | O padrão do parâmetro é o comportamento de hoje; as suítes da `023`, `188` e `201` rodam sem alteração (SC-8654) |
| Zip hostil | Lista fechada de itens, leitura limitada por item, total descomprimido (D-011) |
| Arquivo trocado entre conferir e importar | Resumo do arquivo no vínculo assinado (FR-15723) |
| Promessa maior que a entrega | As diferenças entre as instalações na conferência (FR-15740) |
| Arquivos exportados precisam continuar legíveis | A mesma obrigação que o GPS já tem com os Editais publicados; o guardião da elevação cobre |

## Complexidade

A parte maior é a interface da conferência. Ela não clona a tela da `183`: tem modelo próprio, mais curto, porque um arquivo exportado não tem decisões a pedir.
