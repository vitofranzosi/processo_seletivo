# Contract: segurança e operação

## Autorização

| Operação | Regra |
|---|---|
| candidato vê/envia evidência | sessão com `identity_subject` da solicitação |
| gestão vê caso/arquivo | capacidade de conferência cobrindo todos os Perfis do caso, ou gestão integral do Processo |
| registra consulta/manifestação | mesma autorização de análise, reavaliada no objeto |
| decide/revisa | `pode_gerir_comissao` no Processo |
| elimina bytes | capacidade administrativa explícita + comando com banco declarado |

Fora do escopo institucional ou da identidade responde 404; falta de capacidade conhecida no mesmo
escopo segue a gramática 403 existente. Ocultar botão não é controle.

## Arquivos

- somente PDF conforme política existente, com limite, assinatura, tamanho e hash;
- nome interno opaco; nome original não aparece em URL, log ou auditoria;
- armazenamento sob raiz privada;
- leitura revalida escopo e hash e grava `AcessoAEvidencia`;
- resposta `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff` e CSP `sandbox`;
- nenhum documento ou token em e-mail.

## Dados e redaction

- CPF completo e nascimento aparecem apenas no dossiê autorizado e nunca em fila, métrica ou log;
- auditoria usa IDs opacos, operação, ator, motivo e correlação;
- mensagens externas são invariantes quanto à existência de CPF/caso;
- motivo livre recebe orientação para não copiar PII; sentinelas sintéticas verificam saídas.

## Mutação e concorrência

- POST + CSRF em toda mutação;
- decisão/revisão usa revisão, assinatura, trava e chave de idempotência;
- detecção usa transação, lock por Edital/CPF e restrições únicas;
- falha do storage/correio fecha com segurança sem desfazer Inscrição enviada;
- nenhuma chamada externa automática.

## Retenção

O comando de eliminação exige `--banco` igual ao banco conectado, suporta `--dry-run`, seleciona
evidência após encerramento + prazo publicado, elimina somente bytes e grava ato. Falha de storage
não marca eliminação. Backup e restauração permanecem responsabilidade do runbook institucional.

## Observabilidade

Métricas apenas agregadas: casos por estado, prazo, falhas de despacho e duração da fila. Alertas
não carregam CPF. Correlação liga submissão, caso, decisão, gate e aviso. Não existe bypass do gate;
contingência é ajuste normativo do cronograma quando cabível.

## Provas mínimas

- matriz positiva/negativa por papel, unidade, Edital, Perfil, identidade e ID manipulado;
- concorrência real no PostgreSQL para detecção, decisão, gate e reenvio;
- PDF inválido/ativo/excessivo e cabeçalhos de entrega;
- redaction em aviso, resposta, log e auditoria com sentinelas;
- contrato parametrizado para todos os consumidores;
- eliminação dry-run, repetição, falha de storage e reprodução da decisão;
- jornada Playwright com dados sintéticos e mascarados.
