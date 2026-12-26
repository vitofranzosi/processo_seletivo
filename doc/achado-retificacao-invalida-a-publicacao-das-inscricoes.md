# Toda Retificação invalida a publicação das inscrições do Edital com CPF coincidente decidido

**Encontrado em**: 17/12/2026, no GPS em `gps.cefor.cefetes.br`, Edital 101/2026. Depois de
consolidar as inscrições, a Prova de Títulos e a Prova de Desempenho Didático aparecem como
**impedidas** em todas as listas (AC, PCD, PPIQ, PTT), e a alocação dos avaliadores não anda.

**Validado em**: 17/12/2026, contra a `main` em `34209c49`, por um teste descartável de integração
contra PostgreSQL, que não foi versionado. A receita está em *Como reproduzir*.

**Estado**: **corrigido em 26/12/2026** pela [`225`](../specs/225-forca-tarefa-de-pendencias/spec.md)
(FR-12730), pela segunda saída abaixo, que alcança também os atos já gravados: quando a assinatura
muda, compara-se quem estava no ato e sob quais decisões. Decisão nova ou revista, caso pendente,
inscrição que entrou ou saiu e mudança do teto por candidato continuam a fazer divergir. A situação e
o resultado do item ficam de fora de propósito, porque mudam por recurso, que tem caminho próprio. O
que segue é o registro de 17/12, como foi escrito.

**Estado em 17/12**: confirmado, e não corrigido. Para destravar o Edital hoje, emite-se a correção sucessora
da publicação das inscrições (ver *Contorno*). A correção do sistema é decisão do usuário.

---

## O que se viu

O Centro de Controle do Edital mostra, em cada Etapa:

> Existe ato anterior incompatível com a participação vigente. Emita a correção sucessora antes de
> prosseguir (publicacao_das_inscricoes).

Antes do bloqueio, duas Retificações foram publicadas: a nº 3, em 16/12 às 11h22, e a nº 4, em 17/12
às 14h30. **As duas só alteraram datas do cronograma.** A nº 4 moveu 21 eventos, da "Análise da
prova de títulos" ao "Resultado Final", de 16/12 para o intervalo de 17 a 21/12. Nenhuma mexeu em
vagas, listas ou regras de inscrição. O Edital tem um caso de CPF coincidente já decidido (`182`).

O Gestor lê "Nenhuma ação é sua agora", e a célula impedida não diz quem emite a correção nem onde.

## A cadeia

1. `coincidencias/application/participacao.py::aferir` assina a participação com
   `canonical_sha256` sobre o recorte, as efetivas, as substituídas, as sem efeito, as decisões, os
   casos pendentes **e o `versao.id` da versão vigente**.
2. `divulgacao/application/inscricoes.py::publicar_inscricoes` grava essa assinatura no ato, em
   `assinatura_da_participacao`.
3. `coincidencias/application/divergencias.py::publicacoes_das_inscricoes` declara divergente toda
   publicação sem sucessora cuja assinatura difere da atual. **Qualquer Retificação cria versão
   nova**, e com ela assinatura nova, mesmo que nada na participação tenha mudado.
4. `matriz` só considera a publicação quando ela lista alguma inscrição substituída ou sem efeito.
   Por isso o defeito não aparece em Edital sem CPF coincidente decidido. Neste Edital ele aparece
   sempre, porque a publicação lista as substituídas com essa situação (`FR-8455`, `FR-8456`).
5. `exigir_cadeias_corrigidas` recusa com `ato_anterior_precisa_de_sucessor` toda cadeia posterior:
   relação e sorteio, avaliação, resultado, classificação, ocupação e convocação. O andamento
   (`interface/andamento.py`, `participacao_impedida`) converte a recusa na célula impedida da Etapa.

As outras cadeias da `matriz` comparam só a presença de inscrição substituída, e não a assinatura.
Só a publicação das inscrições tem essa sensibilidade à versão.

## Por que é defeito

O gate existe para a `FR-8457`: *"Decisão revista depois de ato publicado DEVE exigir ato sucessor
ou correção motivada em cada cadeia afetada."* O gatilho previsto é a **decisão revista**. Uma
Retificação que não toca a participação não revê decisão nenhuma, e a publicação continua
descrevendo o certame. Mesmo assim, o sistema exige um ato sucessor que repete a lista anterior.

O bloqueio volta **a cada Retificação**, inclusive depois da correção. Num Edital com CPF coincidente
decidido, toda prorrogação de cronograma no meio da avaliação para as Etapas até que alguém republique
as inscrições. É o uso mais comum da Retificação nessa fase.

## Como reproduzir

Com a fixture `caso_de_cpf_da_maria` e os builders de `tests/builders/coincidencias.py`:

1. Acrescentar a segunda inscrição com o mesmo CPF, encerrar as inscrições e confirmar uma decisão
   que deixe inscrição substituída ou sem efeito.
2. Publicar as inscrições com a assinatura de `participacao.aferir` e itens com as duas inscrições
   (o `_publicar` de `test_reproducao_historica.py`, mais `InscricaoNaPublicacao`).
3. Conferir que `divergencias.cadeias_divergentes(edital) == {}` e que
   `exigir_cadeias_corrigidas(..., cadeia=AVALIACAO)` passa.
4. Criar uma `VersaoConsolidada` nova com `valid_from` agora e **o mesmo conteúdo** da vigente.
5. As efetivas e as substituídas continuam as mesmas, a assinatura muda,
   `cadeias_divergentes` passa a devolver a publicação, e a avaliação recusa com a mensagem acima.

Não é preciso mudar nem uma data. Basta a versão nova.

## Contorno

Quem tem `resultado:publicar` (o papel Publicador) abre o Centro de Controle do Edital, em
**Publicação das inscrições**, gera a prévia sob a versão vigente e confirma a mesma natureza com um
motivo. A sucessora grava a assinatura atual, a anterior deixa de ser divergente
(`sucessoras__isnull=True`), e as Etapas voltam a andar. Isso vale até a próxima Retificação.

## Saídas possíveis (para decidir)

- **Tirar a versão da assinatura usada na divergência.** A assinatura com `versao` continua útil
  para a prévia (`confirmar_com_assinatura`), mas a divergência compararia só a participação:
  efetivas, substituídas, sem efeito e decisões. A norma que afeta a decisão já se confere à parte,
  em `_regra_que_afeta_efeitos` (`FR-8454`).
- **Comparar os itens publicados com a projeção atual**, como `divergencia_do_vigente` já faz para a
  gestão. A publicação diverge quando alguma inscrição mudou de situação, e não quando a versão
  mudou.
- **Manter o comportamento** e torná-lo explícito: a célula impedida passaria a nomear o Publicador e
  levaria à tela da publicação das inscrições. Hoje ela não traz responsável nem link.

A primeira saída tem um custo a mais: as assinaturas já gravadas contêm a versão, e um hash não se
recompõe sem ela. As publicações existentes precisariam de tratamento próprio. A segunda alcança
também os atos já gravados.
