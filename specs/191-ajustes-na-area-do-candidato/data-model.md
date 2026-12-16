# Data Model: Ajustes na Área do Candidato (191)

Nenhuma tabela, coluna ou migration nova. Nenhum ato append-only novo.

## Derivados (não gravados)

### Pendência de identificação

Lida por `acoes_por_inscricao` (`coincidencias/application/evidencias.py`) para as inscrições da
identidade, e ordenada por `pendencias_de_identificacao`.

| Campo | Origem |
|---|---|
| `inscricao_id` | a inscrição própria mais recente do caso (âncora da `182`) |
| `prazo` | fim da solicitação de evidência, ou nenhum |
| `pode_enviar` | `pede_documento`: solicitação existe, sem documento recebido nem reaproveitável, prazo não vencido, caso não dissolvido |
| `recebeu` | há documento recebido ou reaproveitável, ou não há solicitação |
| `rotulo` | "Confirme sua identidade", "Documento recebido" ou "Identificação: prazo encerrado" |

Ordem (FR-9322): prazo crescente, sem prazo por último; no empate, `submitted_at` decrescente.

### Oferta de cancelamento

`_oferta_de_cancelamento` da `190`, sobre `cancelamento.admissao`: `{"pode": bool, "fim": datetime}`
ou nada.

### Limites da data de nascimento

Calculados na data de Brasília pela regra de `ler_data_de_nascimento`:

- `maxima`: ontem (a data precisa ser anterior a hoje, FR-8305 da `180`);
- `minima`: o dia seguinte a "hoje há 121 anos" (no máximo 120 anos completos). Em 29/02 sem
  correspondente, 01/03.

## Sessão

| Chave | Valor | Grava | Remove |
|---|---|---|---|
| `portal_identificacao_mostrada` | `True` | redirecionamento de "Minhas inscrições"; GET da tela de uma pendência; `?todas=1` | `abrir_sessao`, `encerrar` |
