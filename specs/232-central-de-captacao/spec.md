# Feature Specification: Central de captação

**Feature Branch**: `claude/enrollment-monitoring-domain-65841f`, sobre a `main` em `2f795fad5`

**Created**: 2026-12-28

**Status**: implementada na branch, sem merge. Aprovada pelo usuário em 28/12/2026, a partir do
[levantamento do domínio](../../doc/estudo-central-de-captacao-dominio-2026-12-28.md) e do protótipo que ele trouxe no mesmo dia.

> **Faixa de identificadores.** Esta spec abre em **FR-13400** e **SC-7000**; o teto anterior é o da `231`, FR-13321 e SC-6902.

## Por que esta feature existe

O Ifes quer acompanhar, numa televisão, as inscrições chegando: quantas pessoas estão se inscrevendo, em que cursos e de onde. O GPS tem
todos esses números, mas só em telas de gestão, que pedem login e não foram feitas para serem vistas de longe.

A central é uma página para televisão com três níveis: as seleções em andamento, uma seleção e uma oferta (curso, polo ou turma). O tom é
institucional e comemorativo. **Não é um painel administrativo**, e nada nela lembra jogo.

### O que ficou decidido (28/12/2026)

1. Esta entrega é **só com o GPS**. A faixa do Ifes ADS fica fora até a outra equipe expor as atribuições e o encarregado de dados liberar a
   integração.
2. **Sem cadastro novo.** As seleções que aparecem se escolhem no endereço, e a meta é uma regra só, quantas inscrições por vaga.
3. Uma seleção que acabou de abrir não aparece em vermelho.
4. **A central é parte da gestão, com permissão própria.** Entra no menu, pede o login da gestão e mostra a cada pessoa a unidade dela. A televisão abre a
   mesma página por um endereço com chave, sem o login de ninguém. Isto revê a primeira versão desta spec, em que a página não tinha login e só o proxy a
   restringia.

### Em aberto, e por isso desligada em produção

- **P-1**: respondida pelo usuário em 28/12/2026. A meta é de 4 inscrições por vaga, e continua configurável.
- **P-2**: respondida pelo usuário em 28/12/2026. **Não**: a procura pode mudar a escolha do polo, e o painel é da equipe e de quem ela convidar (`233`).
  Televisão, só em lugar de acesso restrito à equipe.
- **P-3**: o encarregado de dados aceita os municípios na televisão, com o mínimo de 5 inscrições? É a mesma consulta pendente da `205`.

### O que fica fora

Ifes ADS e atribuição; cadastro de metas; lista de seleções gravada; comparação com anos anteriores; convocação e matrícula. Uma
chave por televisão ficou fora aqui e entrou na `234`.

## User Scenarios & Testing

### User Story 1: a equipe vê as inscrições chegando (Priority: P1)

A televisão da sala mostra as seleções abertas. Uma pessoa envia a inscrição no Polo Iúna. Em segundos o total sobe, e a tela diz *"Nova inscrição
enviada"*, com o edital e o polo, sem dizer quem é nem de onde.

**Independent Test**: abrir a central, enviar uma inscrição pelo portal e ver o número mudar sem recarregar a página.

**Acceptance Scenarios**:

1. **Given** seleções abertas, **When** a central abre, **Then** mostra o total de inscrições, as vagas e cada seleção com o prazo.
2. **Given** a central aberta, **When** uma inscrição é enviada, **Then** o total e a oferta sobem na consulta seguinte, com a mensagem.
3. **Given** a central aberta, **When** a titular cancela, **Then** o total desce, sem mensagem.
4. **Given** uma oferta que passa de uma inscrição por vaga, ou da meta, **When** a consulta seguinte chega, **Then** a tela comemora uma vez.

### User Story 2: o detalhe de uma seleção e de uma oferta (Priority: P1)

A equipe abre o Edital 28/2026 e vê os sete polos, na ordem do edital, cada um com inscrições e vagas. Abre um polo e vê a evolução e, se o edital
pergunta, os municípios.

### User Story 3: a televisão funciona sozinha (Priority: P2)

A televisão liga com o endereço salvo e passa de uma tela a outra. Se o GPS sai do ar, os últimos números ficam, com o aviso. Quando ele volta, a
tela se atualiza sem comemorar tudo o que perdeu.

### User Story 4: quem acompanha entra pela gestão (Priority: P1)

A diretora tem só o papel Captação. Ela entra na gestão e abre "Central de captação" no menu: vê as seleções da unidade dela, e nada mais da gestão. A
televisão da sala abre a mesma página por um endereço com chave.

**Acceptance Scenarios**:

1. **Given** uma pessoa com a permissão, **When** abre a central pelo menu, **Then** vê só a unidade dela e tem o caminho de volta.
2. **Given** uma pessoa sem a permissão, **When** cola o endereço, **Then** a recusa diz qual permissão falta, e o menu não oferece a central.
3. **Given** ninguém identificado, **When** abre o endereço, **Then** vai para o login e volta à central.
4. **Given** a televisão com o endereço da chave, **When** ele abre, **Then** a central aparece, e a chave some da barra de endereço.
5. **Given** a chave trocada, **When** a televisão consulta, **Then** ela deixa de receber os números.

### Edge Cases

- **EC-1** Edital com uma oferta só: a página do Edital já é a da oferta.
- **EC-2** Só cadastro de reserva: *"Cadastro de reserva"*, sem razão e sem meta. As inscrições contam no total e ficam fora da razão.
- **EC-3** Inscrições suspensas: o total fica, sem contagem regressiva.
- **EC-4** Prazo prorrogado por Retificação: a data nova aparece na consulta seguinte.
- **EC-5** Inscrição numa oferta que a Retificação retirou: conta no Edital e em nenhuma oferta.
- **EC-6** Edital pedido no endereço e não encontrado: a tela diz qual.
- **EC-7** Nenhuma seleção aberta: a tela diz isso e mostra as próximas aberturas.
- **EC-8** Meta alcançada, perdida por um cancelamento e alcançada de novo: não se comemora outra vez.
- **EC-10** A sessão da pessoa vence com a central aberta: a página volta ao login. A consulta automática não prolonga a sessão.
- **EC-9** O GPS foi atualizado com a televisão ligada: a página se recarrega sozinha.

## Requirements

### A. O que entra e como se conta

- **FR-13400** *(precisada pela `233`)*: A central MUST mostrar os Editais publicados com as inscrições abertas ou suspensas, e MUST listar à parte as próximas aberturas.
  A que encerrou as inscrições há até 30 dias MUST continuar para quem não é a televisão (FR-13506 da `233`).
- **FR-13401** *(precisada pela `234`)*: O endereço MUST aceitar os Editais escolhidos, por número e ano. Sem escolha, valem todos os da FR-13400 que a pessoa ou a televisão
  alcança. O que não for encontrado MUST ser dito na tela. A unidade saiu do endereço: é a da pessoa ou a do link (FR-13601 da `234`).
- **FR-13402**: "Inscrições" MUST ser as enviadas menos as canceladas pela titular. Rascunho MUST NOT contar nem aparecer.
- **FR-13403**: Vagas, nomes, período e ofertas MUST vir da versão vigente do Edital, e nunca da elaboração.
- **FR-13404**: A razão por vaga MUST seguir a `040` e a `041`: só as inscrições em ofertas com vaga imediata, recalculada em cada nível, e *"não se
  aplica"* sem vaga imediata.
- **FR-13405**: A meta MUST ser quantas inscrições por vaga se deseja, uma só para todos, na configuração do ambiente.
- **FR-13406**: Uma leitura MUST ver o mesmo instante em todos os números, e o número de consultas MUST NOT crescer com Editais, ofertas ou
  inscrições.

### B. O que não sai

- **FR-13410**: Os dados MUST ser só agregados. Nome, CPF, e-mail, protocolo, identificador de inscrição ou de conta, modalidade de concorrência e
  instante de um envio MUST NOT sair. A menor fatia de tempo é a hora.
- **FR-13411**: Localidade com menos de 5 inscrições no recorte MUST ser somada sem nome, já no servidor. A oferta e o Edital que o relatório omite
  (`100`, FR-2587) MUST NOT ter a distribuição.
- **FR-13412**: A mensagem de inscrição nova MUST NOT dizer o município.
- **FR-13413**: Desligada, a central MUST responder como endereço inexistente. MUST nascer desligada em produção.
- **FR-13414** *(precisada pela `233` e pela `234`)*: Consultar a central MUST NOT gravar nada no GPS, salvo o instante da última consulta de uma televisão, no máximo uma vez por
  minuto (FR-13610 da `234`). O convite, que grava, é da `233`; o link da televisão, da `234`.

### B2. Quem vê

- **FR-13440**: A central MUST exigir a permissão `captacao:consultar` ou a chave da televisão. Sem nenhuma das duas, MUST recusar, qualquer que seja a
  configuração do proxy.
- **FR-13441**: A permissão MUST ser própria. MUST tê-la o papel novo Captação, que não dá mais nada, e o Gestor, que já lê os mesmos números na Visão
  Geral. Nenhum outro papel a ganha.
- **FR-13442**: Com a permissão, a pessoa MUST ver só a unidade em que está, mesmo que o endereço peça outra.
- **FR-13443**: O menu da gestão MUST oferecer a central a quem a alcança, e só com ela ligada.
- **FR-13444** *(substituída pela `234`, FR-13614)*: A chave da televisão é a do link criado na tela, e cada televisão tem a sua. Sem link em vigor, nenhuma entra. Retirá-lo ou
  trocá-lo MUST tirar aquela televisão.
- **FR-13445**: A chave MUST abrir só a central, MUST sair da barra de endereço depois de usada e MUST NOT aparecer em log nem na página.
- **FR-13446**: A consulta automática da tela MUST NOT contar como atividade da pessoa na gestão.

### C. A tela

- **FR-13420**: A tela MUST se atualizar sozinha, sem recarregar, e o relógio MUST andar entre as leituras.
- **FR-13421**: Sem resposta do GPS, os últimos números MUST continuar, com o aviso e a hora da leitura. Na volta depois de mais de um minuto, a tela
  MUST NOT comemorar o que chegou no intervalo.
- **FR-13422**: MUST comemorar, uma vez cada, quando uma oferta ou um Edital passa de uma inscrição por vaga e quando passa da meta **por inscrição
  nova**. O que já estava alcançado ao abrir, o Edital que volta à lista e a Retificação que reduz as vagas MUST NOT ser comemorados.
- **FR-13423**: Abaixo de uma inscrição por vaga, a cor MUST ser neutra até faltarem 3 dias para o fim.
- **FR-13424**: O rodízio MUST poder começar pelo endereço, para a televisão que liga sozinha.
- **FR-13425**: O som MUST começar desligado.
- **FR-13426**: O mapa MUST aparecer só com distribuição a mostrar. Sem ela, o lugar é da evolução ou das inscrições de
  hoje.
- **FR-13427**: A tela MUST funcionar sob a política de conteúdo do GPS, sem estilo nem script no documento.
- **FR-13428**: Em 1920 × 1080, nenhuma tela MUST rolar nem cortar texto, com seis seleções de título longo e com oito ofertas, e nenhum texto MUST
  ter menos de 14 px. A televisão que se apresenta ao navegador como 960 × 540 MUST mostrar o mesmo desenho, em escala.
- **FR-13429**: A tela MUST funcionar em navegador de televisão de alguns anos atrás, equivalente ao Chromium 87.
- **FR-13430**: Onde uma oferta aparece sozinha — a mensagem, a comemoração e a página dela —, a localidade MUST acompanhar o nome, quando ele não a diz:
  um curso em quatro polos tem o mesmo nome nos quatro.

## Success Criteria

- **SC-7000**: Uma inscrição enviada aparece em até 15 segundos.
- **SC-7001**: Os totais da central são os da Visão Geral no mesmo instante.
- **SC-7002**: Com 20 mil inscrições em 10 Editais, a leitura fica abaixo de 1 segundo.

## Operação e ajuda

1. **Cria responsabilidade operacional?** Não. A de guardar a chave da televisão no servidor deixou de existir com a `234`.
2. **Gera pendência para Minhas atividades?** Não.
3. **Altera um fluxo existente?** Não. O menu ganha um item, e o catálogo de papéis, um papel. Nenhum ato do certame conhece a central.
4. **Muda tutorial ou ajuda?** Não.
5. **Pede procedimento novo?** Ligar a chave depois da resposta a P-3 (a P-1 e a P-2 já foram respondidas). Está no [quickstart](quickstart.md).
