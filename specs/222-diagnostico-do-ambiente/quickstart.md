# Quickstart: Diagnóstico do ambiente — o núcleo de verificações

Quatro roteiros. O **A** e o **B** rodam na máquina de quem desenvolve e são cobertos pela suíte. O
**C** e o **D** dependem de um servidor e de pessoas, e são a parte desta feature que nenhum teste
automático fecha.

**A ressalva do parecer de 24/12/2026 vale aqui:** nada foi comprovado na infraestrutura real do
Ifes. Os roteiros C e D são onde isso acontece.

---

## A. Na máquina de desenvolvimento

```bash
cd backend
make preparar DB_NAME=ps_222
uv run python manage.py diagnosticar_ambiente --completo
```

O esperado, num banco novo e sem servidor de correio:

- **veredito "não comprovado"**, com código de saída 1;
- `correio-configuracao` como "não configurado", porque o mecanismo de desenvolvimento não entrega;
- as quatro evidências da infraestrutura como "não verificado", com o motivo "local das evidências
  não declarado";
- `versao` como "não verificado";
- as rotinas como "não verificado", porque nenhuma rodou;
- banco, estrutura, registros imutáveis (98 de 98, nas duas camadas), gravação de arquivos e
  composição de documentos **operacionais**.

Depois, uma rotina:

```bash
uv run python manage.py despachar_avisos
uv run python manage.py diagnosticar_ambiente | grep -A1 "Despacho dos avisos"
```

O despacho sem avisos na fila passa a "operacional", com "última execução bem-sucedida há
segundos". É a `L-01` fechada: fila vazia deixa rastro.

## B. O cenário da auditoria, de novo

O mesmo ambiente fictício que a auditoria usou para mostrar o sistema respondendo "pronto":
settings de produção, com o correio e o diretório apontando para nomes que não resolvem.

```bash
uv run python manage.py diagnosticar_ambiente; echo "saída: $?"
```

O esperado: **veredito "comprometido"**, código 2, com `correio-conexao` e
`diretorio-institucional` em falha, e as capacidades "Inscrição de candidatos", "Acesso da equipe
institucional" e "Convocação e notificações" comprometidas. É o `SC-6001`.

## C. Num servidor de homologação, com quem implanta

**Quem:** uma pessoa da infraestrutura, seguindo só o manual. **Onde:** uma VM limpa, com a mesma
release que irá a produção.

1. **Instalar os scripts e as unidades a partir de `implantacao/`.** Registrar toda divergência
   entre o manual e a máquina: é a primeira vez que eles rodam fora do papel.
2. **Declarar o local das evidências** e conferir que a aplicação não grava nele:
   `sudo -u processoseletivo test -w /var/lib/processoseletivo/evidencias && echo ERRADO`.
3. **Ativar a release** e rodar `sudo ps-manage diagnosticar_ambiente --completo`.
4. **Conferir a versão** mostrada contra o commit construído (`SC-6008`).
5. **Esperar dez minutos** e rodar de novo: as rotinas e as evidências de certificado e de
   verificação externa devem ter saído de "não verificado".
6. **Rodar um backup** e conferir que `evidencia-backup` ficou operacional.
7. **Restaurar** numa segunda VM, rodar `ps-conferir-documentos`, e registrar com
   `sudo ps-registrar-restauracao`. Conferir que `evidencia-restauracao` ficou operacional e que a
   capacidade "Recuperação de dados" saiu de "não comprovada".
8. **Apontar o monitor externo** para `/diagnostico` e conferir a resposta de fora e de uma origem
   não autorizada (403).

**Sucesso:** nenhuma verificação feita pelo próprio GPS em falha, e toda "não verificado" restante
com o responsável nomeado (`SC-6009`).

## D. As quedas, provocadas

No mesmo servidor de homologação. Cada uma é desfeita antes da seguinte.

| # | O que se faz | O que se espera | Requisito |
|---|---|---|---|
| 1 | `systemctl stop ps-avisos.timer` | Em até 20 minutos, `rotina-despacho-dos-avisos` em falha, "Convocação e notificações" comprometida, `/diagnostico` com 503, alerta do monitor | `SC-6004` |
| 2 | Trocar a senha do correio por uma errada e reiniciar | Na contínua seguinte, `correio-conexao` em falha; o alerta chega pelo monitor, e **não** por e-mail | FR-12464 |
| 3 | Com o correio ainda errado, pedir um código no portal com uma caixa da equipe | A tela do candidato é a de sempre; `entrada-dos-candidatos` mostra um pedido e nenhum aceito | FR-12428 |
| 4 | Corrigir o correio, pedir o código com uma caixa **externa** autorizada, e entrar | `entrada-dos-candidatos` mostra pedido, aceito e entrada concluída, os três separados | FR-12428 |
| 5 | Encher o volume dos documentos até 86% com um arquivo descartável | `volumes` em falha, "Submissão de documentos" comprometida | FR-12422 |
| 6 | Apagar o arquivo de um documento de teste | Na completa, `documentos-integridade` em falha, com a quantidade e a origem | FR-12423 |
| 7 | `systemctl stop ps-verificar.timer` | Em até 20 minutos, `/diagnostico` responde "não comprovado" | FR-12462 |
| 8 | Dar escrita à aplicação no local das evidências | As quatro evidências viram "não verificado" | FR-12442 |

O item 4 é o teste de autenticação pelo portal que o parecer manda manter: uma caixa externa
autorizada, sem inscrição e sem Edital fictício. Fica o registro de identidade dessa caixa, que o
manual já aceita e documenta.

---

## O que estes roteiros não provam

- Que a mensagem chega à caixa de entrada de todo provedor.
- Que o servidor aguenta o último dia de inscrições.
- Que um certame inteiro funciona: isso é o ensaio em homologação com os cenários de treinamento,
  critério de GO-LIVE (FR-12471), e não desta feature.
