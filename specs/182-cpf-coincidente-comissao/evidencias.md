# Evidências de implementação e verificação — spec 182

**Data**: 2026-11-25
**Ambiente**: Docker Compose local, PostgreSQL 18, quatro workers
**Produção**: não executada nem autorizada

## Veredito automatizado

A implementação está apta para a validação manual guiada local. Não há falha automatizada aberta.
Produção continua bloqueada pela política institucional de retenção e pelo aceite manual.

| Verificação | Resultado |
|---|---|
| `ruff check` | verde |
| `ruff format --check` | verde; 2.443 arquivos formatados |
| `manage.py check` | verde; nenhum problema identificado |
| `makemigrations --check --dry-run` | verde; nenhuma mudança não declarada |
| suíte PostgreSQL completa | **22.164 passaram, 21 pulados, 0 falhas**, em 2.296,49 s |
| contratos e guardiões estáticos direcionados | 279 passaram |
| regressão de desempenho e integração da feature após otimização | 52 passaram |
| jornada real de navegador da feature | 1 passou |
| carga de 10.000 inscrições e 500 casos | passou, sem N+1 |
| proteção append-only | 78 de 78 tabelas sem `UPDATE` nem `DELETE` para o runtime |

Os 21 pulos são capacidades deliberadamente executadas apenas sob configuração própria, como
serviço real, corpus/tokenizer, fotografia e bancos do piloto e validação PDF/A. Nenhum pulo é uma
jornada obrigatória desta feature.

## Regressões encontradas e resolvidas

A primeira rodada completa encontrou 34 falhas de compatibilidade. Foram corrigidos o contrato
OpenAPI, a cobertura do assistente, os rótulos de Retificação, os inventários do README e das folhas
estáticas, a estabilidade temporal dos testes de agenda e o custo da prontidão em Editais legados.

Depois disso, uma rodada completa ficou com cinco falhas, todas de orçamento: o relatório calculava
dois recortes e cada um relia versão e universo para um gate inexistente em Editais legados. O
cálculo agora não paga pelo gate quando a regra publicada está ausente e, quando está presente,
reutiliza a versão e o conteúdo já lidos. Os cinco casos passaram isolados e a rodada completa final
confirmou o resultado verde acima.

## Evidências funcionais e de segurança

- dois envios concorrentes com o mesmo CPF são aceitos e formam um único caso;
- o documento privado é isolado por identidade e por capacidade, com `no-store`, `nosniff` e
  sandbox de conteúdo;
- a prévia da decisão usa HMAC sobre caso, revisão, universo, versão, conclusões, efeitos e
  fundamentação;
- paginação e autorização são aplicadas no banco antes da contagem da fila;
- busca administrativa aceita protocolo e não ecoa CPF;
- avisos, erros, logs e auditoria têm sentinelas contra exposição de dados pessoais;
- sorteio, avaliação, resultado, classificação, recurso, ocupação, convocação e publicações
  posteriores passam pela participação efetiva;
- atos anteriores não são reescritos: revisão tardia exige sucessores e preserva a reprodução;
- o comando de retenção tem `--dry-run`, banco explícito e preserva hash, metadados e decisão.

## Pendente para o usuário

A tarefa T078 permanece aberta. S1, S2 e os retestes corrigidos de S3, S4 e S5 foram aprovados com
dados sintéticos no ambiente local. S3 também revelou a troca de identidade causada por ordem instável na
prévia; a correção passou a compartilhar uma ordenação determinística entre GET e POST e foi
confirmada por regressão PostgreSQL e nova conferência visual.

Ainda devem ser executados os checkpoints não registrados do roteiro em
[validacao-guiada.md](validacao-guiada.md), especialmente S6 e os gates finais com e sem sorteio,
antes de qualquer decisão de publicação. Produção continua fora do escopo.

Em 01/12/2026, a expiração da primeira massa foi tratada sem reescrever atos publicados. O
preparador local ganhou rodada append-only e duração explícita das inscrições; seis regressões
unitárias, Ruff e check do Django ficaram verdes. A rodada 2 criou os Editais 84/2026 e 85/2026,
com inscrições abertas até 08/12/2026, e a repetição do comando confirmou a idempotência.

Também em 01/12/2026, o S2 confirmou a composição das duas regras publicadas no Edital 84/2026.
Quatro envios da mesma pessoa produziram um único caso: o P1 anterior foi substituído pelo P1 mais
recente; esse P1 recente foi então substituído pelo limite de duas inscrições do Edital; P2 e P3
permaneceram efetivos. A conferência direta da decisão persistida confirmou efeitos, razões e
referências, e as quatro sessões do portal exibiram somente o resultado do próprio protocolo.

## Fechamento da T078 — 02/12/2026

O registro histórico acima descreve o estado anterior ao encerramento. A validação guiada foi
concluída com dados sintéticos: S1 a S6 foram aprovados, incluindo ausência de documento/resposta,
mesma pessoa em mais de um Perfil, limite total do Edital, pessoas distintas, CPF informado
incorretamente e possível uso indevido sem conclusão automática de fraude.

Também foram aprovados os caminhos da presidência e do Gestor de contingência, o isolamento dos
documentos e efeitos, a revisão sucessora, os avisos neutros e os gates de publicação das
inscrições, avaliação, classificação, sorteio, resultado e convocação. Os atos continuaram
append-only e as inscrições não efetivas permaneceram enviadas e auditáveis.

Na verificação final dirigida prevista no quickstart:

| Verificação | Resultado em 02/12/2026 |
|---|---|
| `ruff check` | verde |
| `ruff format --check` | verde; 2.450 arquivos já formatados |
| `manage.py check` | verde; nenhum problema identificado |
| `makemigrations --check --dry-run` | verde; nenhuma mudança não declarada |
| suíte PostgreSQL dirigida da feature | **104 passaram, 0 falhas**, em 43,18 s |

A T078 está concluída. Nenhuma migration foi aplicada nesta rodada, nenhum dado real foi usado e
nenhuma publicação ou implantação em produção foi executada.
