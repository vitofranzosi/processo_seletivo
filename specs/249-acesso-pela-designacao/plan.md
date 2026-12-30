# Implementation Plan: Acesso pela designação

**Branch**: `claude/249-acesso-pela-designacao` | **Date**: 2026-12-30 | **Spec**: [spec.md](spec.md)

**Depende da `248`** (o estado de acesso na comissão). A `250` depende desta.

| Peça | Arquivo |
|---|---|
| Papéis, comissões e suspensões da pessoa, numa consulta | `seguranca/application/acessos.py` (`acesso_da_pessoa`) |
| Suspender e reverter na unidade | `seguranca/application/suspensao_na_unidade.py`, `seguranca/models.py`, migration `0004` |
| Ator derivado | `seguranca/domain.py`, `interface/identidade.py` |
| Recorte da leitura | `publicacoes/application/leitura_do_nao_publicado.py`, `interface/agenda.py` |
| Telas | `interface/acessos.py`, `acessos.html`, `acessos_da_pessoa.html`, `acessos_suspensao.html` |

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| Negar por padrão | Ator derivado sem permissão, e recorte que responde 404 fora da comissão |
| Menor privilégio | Só os Processos da comissão, e só enquanto dura |
| Auditoria | Suspensão e reversão append-only, com motivo; a entrada diz a origem |
| Nada é excluído | Nenhum dado existente é tocado |

## Riscos

- **Uma tela nova que liste Processos sem passar pela porta de leitura** mostraria a unidade inteira. O teste percorre as rotas com Processo e Edital, e a lista e a agenda.
- **Duas tabelas append-only**: o provisionamento passa de 100 para 102.
