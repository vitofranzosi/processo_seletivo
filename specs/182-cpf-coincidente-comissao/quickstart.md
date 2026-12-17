# Quickstart de validação: CPF coincidente

> **Atualizado pela `193` (FR-9572, 16/12/2026).** Todo Edital tem o tratamento, sem configuração:
> não há regra a declarar, Eventos de evidência e de revisão a criar nem caixa institucional. O
> envio do documento vai até o fim do período de inscrições, a decisão vale na confirmação e as
> etapas só avançam com o período encerrado e sem caso pendente. O roteiro próprio da simplificação
> está em [`specs/193-cpf-coincidente-em-todo-edital/quickstart.md`](../193-cpf-coincidente-em-todo-edital/quickstart.md).

Este roteiro valida localmente a jornada sem publicar em produção. Use somente dados sintéticos.

## Preparação

```bash
cp backend/.env.example backend/.env
docker compose up --build
docker compose exec app python manage.py migrate --check
docker compose exec app python manage.py seed_demo
```

Depois da preparação, `provisionar_papeis` deve informar **78 de 78** tabelas append-only
protegidas. O primeiro número igual a zero indica que faltou a segunda passagem de provisionamento.

Portal: <http://localhost:8000/selecoes/>. Gestão: <http://localhost:8000/gestao/>. E-mails:
<http://localhost:8025>.

O Edital de ensaio deve estar em elaboração, com o período de inscrições aberto e ao menos dois
Perfis; desde a `193` não há nada a configurar para o CPF coincidente. Publique-o pelo fluxo normal.
Não manipule o banco para demonstrar a feature.

## Cenário 1 — fluxo sem coincidência

1. Entre com um e-mail sintético, leia o código no Mailpit e informe nome, CPF válido de teste e
   nascimento em “Seus dados”.
2. Envie uma Inscrição.
3. Confirme “Inscrição enviada” e ausência de mensagem acusatória.
4. Verifique que nenhum caso foi criado na fila.

Resultado: jornada atual preservada, sem tela extra para quem não tem coincidência.

## Cenário 2 — coincidência e documento opcional

1. Com outro e-mail, use o mesmo CPF e nascimento e envie no mesmo Edital.
2. Confirme que o protocolo é emitido antes do documento.
3. Na área da primeira e da segunda identidade, confira ação própria e nenhum dado alheio.
4. Envie PDF sintético por uma identidade; deixe a outra sem arquivo.
5. Rode `docker compose exec app python manage.py despachar_avisos` e veja mensagens neutras.

Resultado: um caso, duas integrantes, solicitações idempotentes e envio nunca bloqueado.

Antes de constituir a comissão, entre como Gestor e confirme que o caso aparece em **Minhas
atividades** e que o link abre a fila. A publicação do Edital não deve ter exigido comissão ou
presidência. No Mailpit, confira também o aviso operacional dirigido ao Gestor (ou à presidência,
quando houver): ele deve citar somente o Edital e “Minhas atividades”, sem CPF, nome, e-mail de
candidato ou protocolo. Desde a `193` não há cópia a caixa institucional.

## Cenário 3 — decisão da comissão

1. Na gestão, abra a fila a partir do Edital e o dossiê.
2. Verifique CPF e nascimento somente ali e registre uma consulta cadastral sintética.
3. Registre que se trata da mesma pessoa; deixe explícita a limitação da identidade sem arquivo.
4. Confira na prévia todas as inscrições, ordem e efeitos.
5. Confirme com motivo e chave idempotente; repita a requisição.

Resultado: uma decisão, última Inscrição efetiva por Perfil, anteriores substituídas e trilha sem
PII.

Depois de constituir uma presidência, crie outro caso e confirme que ele aparece em **Minhas
atividades** da presidência. O Gestor continua encontrando a fila pelo Centro do Edital e conserva a
capacidade de agir, mas não recebe na lista pessoal o trabalho já atribuído à presidência.

## Cenário 4 — pessoas distintas, CPF incorreto e possível uso indevido

Repita o caso em três variações e registre separadamente relação, situação do CPF e compatibilidade
da identificação. Confirme que:

- somente o grupo compatível permanece apto a produzir vantagem;
- CPF incorreto não reescreve a Inscrição e deixa a inscrição incompatível sem efeito;
- possível uso indevido não aparece como fraude nem gera punição automática;
- falta de resposta não impede decisão nem vira fundamento.

## Cenário 5 — teto entre Perfis

Com teto 2, crie três Inscrições em Perfis diferentes para identidades reconhecidas como a mesma
pessoa. A prévia deve manter as duas mais recentes depois da unicidade por Perfil. Sem teto, deve
manter uma por Perfil.

## Cenário 6 — gates com e sem sorteio

Antes da decisão, tente:

- prévia/confirmação da publicação das inscrições;
- relação de habilitados e sorteio;
- distribuição e abertura de avaliação;
- ocorrência/consolidação de resultado;
- classificação, recurso dependente, ocupação e convocação.

Todos os pontos alcançados devem recusar o recorte e levar à fila. Depois da decisão, devem usar o
mesmo conjunto. A relação de recebidas continua contendo todos os envios.

## Cenário 7 — revisão e história

Registre o pedido de revisão recebido pelo atendimento informado no Edital — desde a `193` não há
prazo de revisão, e o pedido devolve o caso à pendência —, abra revisão e confirme decisão
sucessora. Verifique que o recorte volta a ficar bloqueado, que atos anteriores continuam
consultáveis e que o próximo ato exige sucessão/correção quando a assinatura mudou.

## Cenário 8 — autorização e privacidade

Tente acessar caso e PDF como candidato alheio, membro de outro Processo, conferente parcial e ator
sem permissão. Verifique 404/403 conforme a gramática existente. Inspecione URL, cabeçalhos, logs,
auditoria e e-mail com sentinelas sintéticas; nenhum CPF completo, nascimento, arquivo ou token deve
vazar.

## Cenário 9 — concorrência

Execute os testes PostgreSQL de duas submissões simultâneas, duas decisões, decisão versus nova
integrante e confirmação de prévia envelhecida. Deve haver um caso, uma decisão vigente e recusa de
assinatura obsoleta.

## Cenário 10 — retenção

Com Processo encerrado e datas sintéticas, rode dry-run do comando de eliminação com banco explícito,
depois a execução. Bytes somem; hash, metadados, decisão e ato permanecem. Repetir não duplica ato.

## Verificação automatizada

Durante o desenvolvimento, rode recortes:

```bash
docker compose exec app make lint check
docker compose exec app make test-pg DB_NAME=ps_182 PYTEST_ADDOPTS="tests/unit/coincidencias tests/integration/coincidencias tests/authorization/test_coincidencias.py tests/security/test_operacoes_de_coincidencia.py" PYTEST_WORKERS=0
```

Antes do handoff, rode uma única suíte integral contra PostgreSQL:

```bash
docker compose exec app make test-pg DB_NAME=ps_182
```

O QA guiado com o usuário acontece depois da implementação e antes de qualquer produção.
