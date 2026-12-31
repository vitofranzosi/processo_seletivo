# Implementation Plan: Equipe do Processo

**Branch**: `claude/250-equipe-do-processo` | **Date**: 2026-12-30 | **Spec**: [spec.md](spec.md)

**Depende da `248`** (conferência de saída, avaliação parada, situação de acesso) **e da `249`** (integrar a comissão basta para entrar).

| Peça | Arquivo |
|---|---|
| Compor a equipe e passar a presidência | `comissoes/application/equipe.py` |
| Substituir, com as avaliações pendentes | `avaliacoes/application/substituicao.py` |
| Busca para quem gere a comissão | `seguranca/application/acessos.py` (`procurar_para_a_comissao`) |
| Leitura da página, prontidão, responsabilidades e reaproveitamento | `interface/equipe.py` |
| Atos e painéis | `interface/views_da_equipe.py` |
| Telas | `equipe.html` e os parciais `_equipe_*.html`, `telas/equipe.css`, `equipe.js` |

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| Regras no domínio | A página chama os comandos existentes, e não decide |
| Negar por padrão | A porta é conferida antes da leitura e antes da busca |
| Auditoria | Cada passo deixa o evento do comando dele |
| Nada é excluído | Sem migration; a concluída não é tocada |

## Riscos

- **Outra tela que cite Comissão ou Alocação por Etapa.** Os endereços antigos redirecionam, e os textos das telas foram trocados.
- **O custo da leitura.** Uma página faz o trabalho de duas. O teste de escala prende o número de consultas.
