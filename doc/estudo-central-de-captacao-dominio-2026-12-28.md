# Central de monitoramento da captação: o domínio do GPS e a integração com o Ifes ADS

*28/12/2026 · `main` em `2f795fad5` · levantamento para orientar os protótipos dos painéis. Nada foi implementado nem alterado no GPS.*

**Como ler as marcas**

| Marca | Quer dizer |
|---|---|
| ✅ **Implementado** | Existe no código do GPS hoje |
| 🧮 **Derivável** | Sai dos dados já gravados, mas falta a consulta ou o endpoint |
| 🔧 **Evolução** | Exige dado, tela, cadastro ou decisão que ainda não existe |
| ❓ **A confirmar no Ifes ADS** | Depende do código do Ifes ADS, que **não foi lido** |

**Limite deste levantamento.** O repositório do Ifes ADS não está nesta máquina nem acessível pela conta do GitHub usada. O que se afirma sobre ele vem do contrato v1, do roteiro de homologação da spec 210 e de informação do usuário de 07/09/2026. A seção 3.6 lista o que perguntar à equipe da H17.

---

## 1. Síntese: o que muda nos protótipos

1. **Os três níveis servem, com um ajuste.** Conjunto de Editais → Edital → Perfil é a hierarquia real. O Edital de um Perfil só pula o terceiro nível. A **campanha não é um nível**: ela atravessa Editais e Perfis.
2. **"Inscrição confirmada" não existe no GPS.** O equivalente é a inscrição **enviada** (`SUBMETIDA`). O número **pode cair**, porque a pessoa pode cancelar enquanto o período está aberto. O protótipo atual só sabe somar.
3. **Inscrição não é pessoa.** Dentro de um Perfil, uma conta tem no máximo uma inscrição válida. No Edital e no conjunto, a mesma pessoa pode aparecer várias vezes.
4. **Meta não existe em nenhum lugar do GPS.** Precisa de cadastro próprio e de alguém que responda por ela.
5. **O funil de e-mail não desce ao Perfil.** Envio, abertura e clique são da campanha. Só a inscrição atribuída tem Perfil.
6. **Inscrição atribuída não é inscrição que clicou.** Pelo roteiro de homologação, basta a pessoa ter sido contatada **antes** de se inscrever; o clique não é exigido. Dividir atribuídas por cliques, como o protótipo faz ("12,7% dos que clicaram"), afirma algo que o dado não mostra.
7. **O mapa só existe para o Edital que decidiu perguntar o município antes de publicar.** O padrão é "Não", os seis modelos do GPS vêm com "Não", e a escolha não muda por Retificação.
8. **O GPS não nomeia localidade com menos de 5 inscrições.** Anunciar na TV "Nova inscrição: Serra · ES" ou "Novo município alcançado" contraria essa regra quando o grupo é pequeno.
9. **Nenhum dos dois sistemas tem tudo.** O GPS não sabe quais inscrições foram atribuídas. O Ifes ADS não recebe vagas, período nem município. O painel precisa compor as duas fontes.
10. **A integração está pronta no GPS e desligada em todo ambiente.** Faltam o encarregado de dados, a menção na política de privacidade do Ifes e a homologação entre os dois sistemas.

---

## 2. Estrutura do domínio

### 2.1 Hierarquia

```mermaid
erDiagram
    UNIDADE ||--o{ PROCESSO_SELETIVO : "escopo (codigo)"
    PROCESSO_SELETIVO ||--o{ EDITAL : contem
    EDITAL ||--o{ VERSAO_CONSOLIDADA : "publica e retifica"
    EDITAL ||--|{ PERFIL_DE_VAGA : oferta
    EDITAL ||--o{ EVENTO_DO_CRONOGRAMA : "um deles e o periodo de inscricoes"
    PERFIL_DE_VAGA ||--o{ MODALIDADE_DE_CONCORRENCIA : "cotas e ampla"
    PERFIL_DE_VAGA ||--o{ LINHA_DO_QUADRO : "vagas por lista"
    CONTA_DO_CANDIDATO ||--o{ INSCRICAO : faz
    EDITAL ||--o{ INSCRICAO : recebe
    PERFIL_DE_VAGA ||--o{ INSCRICAO : "por UUID publicado"
    INSCRICAO ||--o| CANCELAMENTO : "ato da titular"
    INSCRICAO ||--o{ CONVOCACAO : "depois da selecao"
    CONVOCACAO ||--o{ DESFECHO : "aceite, desistencia..."
    CAMPANHA }o--o{ EDITAL : "ligada no Ifes ADS (cardinalidade a confirmar)"
    CAMPANHA ||--o{ ANUNCIO : "Ifes ADS"
    ANUNCIO ||--o{ CONTATO_ENVIADO : "SegmentacaoAnuncio"
    LEAD ||--o{ CONTATO_ENVIADO : recebe
    LEAD |o--o{ INSCRICAO : "vinculo por CPF ou e-mail"
```

| Entidade | O que é | Papel no painel |
|---|---|---|
| **Unidade** | Campus ou centro (`codigo`, `sigla`, `nome`) | Filtro e assinatura. O escopo dos dados é `institution_scope`, um código em texto |
| **Processo Seletivo** | O certame administrativo; reúne um ou mais Editais | Agrupador opcional. Não precisa de tela |
| **Edital** | O ato normativo publicado: número, ano, título, período, regras | Nível 2 |
| **Perfil de vaga** (`PerfilVaga`) | A unidade de oferta: tem vagas, requisitos, listas e inscrições | Nível 3 |
| **Modalidade de concorrência** | Ampla, PPI, PcD etc., dentro de um Perfil | **Não mostrar na TV** (dado sensível por associação) |
| **Versão consolidada** | O conteúdo publicado em vigor, já com as Retificações | **Fonte de vagas, nomes e período** |

⚠️ **Leia sempre a versão vigente, e nunca as tabelas de elaboração.** A Retificação não reescreve `PerfilVaga`. Depois da primeira, `PerfilVaga.immediate_vacancies` pode estar errado; o certo é `VersaoConsolidada.content["profiles"]`.

### 2.2 O que é um Perfil de vaga

O Perfil é **aquilo a que a pessoa se inscreve**. Nos Editais reais, ele é um curso, um polo, uma turma ou uma função. Por isso, para o público, a spec 205 já o chama de **"curso ou oferta"**.

- **Identidade:** `id` (UUID, estável entre versões) e `code` (único no Edital, como `P01` ou `010`).
- **Descrição:** `name`, `locality` (texto livre, muitas vezes vazio), `workload`, `requirements`.
- **Oferta:** `immediateVacancies` (vagas imediatas), `reserveType` (`NONE`, `LIMITED`, `UNLIMITED`) e `vacancyTable` (a divisão por lista).

**Como os conceitos acadêmicos aparecem:**

| Conceito | No GPS | Consequência no painel |
|---|---|---|
| **Curso** | Não é entidade. Está no nome do Perfil ou no título do Edital | Não dá para somar "todas as ofertas do curso X" com segurança 🔧 |
| **Campus** | A Unidade do Edital, ou texto em `locality` | Unidade é confiável; `locality` é só rótulo |
| **Polo** | Quase sempre um Perfil por polo, com o polo no nome | Funciona como nível 3, mas o polo não tem código IBGE 🔧 |
| **Turma** | Às vezes é o Perfil (59/2026); às vezes não existe no sistema (58/2026) | Não prometer visão por turma |
| **Turno** | Não existe como campo | Só se estiver no nome do Perfil |
| **Modalidade de ensino** (EaD, presencial) | Não existe como campo; não confundir com Modalidade de concorrência | 🔧 |
| **Distribuição de vagas** | `vacancyTable`: linha geral (ampla) mais uma linha por Modalidade | O total do Perfil basta para o painel |
| **Natureza** (estudante, bolsista, tutor, servidor) | **Não existe no Edital.** Só os modelos da biblioteca têm `categoria` (ESTUDANTES, BOLSISTAS, TUTORES) | O painel de captação de estudantes precisa de uma **lista escolhida de Editais** |

Sobre a natureza: a declaração do Requerimento de Matrícula parece um bom filtro, mas não é. Nenhum dos quatro modelos de estudantes a usa; eles tratam o requerimento como documento, fora do recurso próprio do GPS.

### 2.3 Exemplos representativos

Os números são dos Editais reais do Cefor/Ifes, lidos dos modelos do repositório e da avaliação de capacidade de 12/09/2026.

| Porte e forma | Edital | Perfis | Vagas | O que ensina ao painel |
|---|---|---|---|---|
| **Um Perfil, poucas vagas** | 69/2026, Técnico em Multimeios Didáticos | 1 | 6 + cadastro de reserva | Sem nível 3. A razão explode (6 vagas) e não deve ser o destaque |
| **Vários cursos** | 58/2026, FIC unificado | 3 cursos | 200 + 200 + 120 = 520 | Perfil = curso. Limite de 1 inscrição por pessoa |
| **Turma como Perfil** | 59/2026, Libras A1 | 2 turmas | 40 + 40 | Perfil = turma, distinta por dia e horário |
| **Um curso, vários polos, com cotas** | 28/2026, Informática na Educação | 7 polos | 7 × 40 = 280 (28 ampla, 10 PPI, 2 PcD em cada) | **O caso-guia do protótipo** |
| **Só cadastro de reserva** | 89/2026, Mediador Pedagógico | 2 no modelo | 0 | Não há razão por vaga. E não é captação de estudantes |
| **Grande escala, sem divisão** | 158/2024, FIC Educação Especial | 1 | 2.719 | Um Perfil só, com volume que pede agregação das celebrações |
| **Inscrição fora do GPS** | 76/2026, Secretaria Escolar | 5 polos | Cadastro de reserva | Inscrição pelo SIGAA: o GPS não tem o que contar |

Observações:

- O 28/2026 tem o polo **no nome** ("Polo Iúna") e `locality` vazia. Já o modelo do 89/2026 usa `locality` ("Campus de Alegre").
- O 154/2025 real dividia cada polo entre dois públicos; o modelo ficou só com o público geral (5 polos × 36 = 180).

### 2.4 Os três níveis são suficientes?

**Sim, com quatro adequações:**

1. **Nível 1 é "seleções com inscrições em andamento"**, e não "campanhas". Defina o conjunto: Editais publicados, **da lista de captação**, com período aberto. Mostre os suspensos à parte.
2. **Nível 2 e 3 se fundem quando há um Perfil só.** O detalhe do Perfil vira a tela do Edital.
3. **O nome na tela é "curso", "polo" ou "oferta"**, conforme o Edital. "Perfil de vagas" é termo interno.
4. **A campanha é um eixo próprio.** Ela aparece como faixa do nível 2 ou numa tela sua, e nunca como dona das inscrições.

---

## 3. Integração com o Ifes ADS

### 3.1 Situação

| Parte | Estado |
|---|---|
| Descoberta, montagem, assinatura, envio, repetição e registro no GPS | ✅ Implementado (spec 210, PR #709) |
| Chave `INTEGRACAO_IFES_ADS` | ✅ Existe, **desligada em todo ambiente** |
| Encarregado de dados e política de privacidade | 🔧 Pendente; a spec proíbe ligar antes |
| Homologação de ponta a ponta com o Ifes ADS (SC-5204) | 🔧 Pendente |
| Evento do Ifes ADS **para** o GPS | Não existe. O fluxo tem **um só sentido** |

Os 64 testes de integração do lado do GPS passam nesta versão (rodados em 28/12 contra PostgreSQL).

### 3.2 Eventos

Todos vão do GPS para o Ifes ADS, um por requisição: `POST /api/v1/processo-seletivo/eventos/`.

| Tipo | Quando | Leva dado pessoal? | Uso no painel |
|---|---|---|---|
| `edital_atualizado` | Publicação, Retificação em vigor, encerramento, cancelamento | Não | Nome e situação do Edital |
| `inscricao_enviada` | A pessoa envia a inscrição | **Sim**: CPF e até 10 e-mails | **A conversão** |
| `inscricao_cancelada` | A própria pessoa cancela | Não | Descontar do total |
| `convocada` | Convocação original para vaga ou suplência | Não | Depois da captação |
| `desfecho_da_convocacao` | Aceite, desistência, não atendimento etc. | Não | Depois da captação |

**Como a entrega funciona:**

- Um comando roda a cada minuto, lê os atos já gravados e envia até 200 por execução. Nenhum ato do GPS espera o Ifes ADS.
- A **meta** de projeto é entregar 95% em até 3 minutos. Ainda não foi medida em produção.
- Em falha, há repetição em intervalos crescentes por até 7 dias. O `id_evento` é sempre o mesmo para o mesmo ato, e a repetição não duplica nada.
- **A ordem de chegada não é garantida.** Um cancelamento pode chegar antes do envio.
- Atos anteriores ao marco `INTEGRACAO_IFES_ADS_DESDE` **nunca** são enviados. Se o marco for tardio, o total do Ifes ADS será menor que o do GPS.

### 3.3 Payloads

Capturados do código em 28/12, rodando os testes com dados sintéticos. Identificadores, CPF e e-mails foram trocados por exemplos.

**Inscrição enviada**, a única com dado pessoal:

```json
{
  "versao": 1,
  "id_evento": "db577eae-ab9f-50f0-9a16-13c4a832a10f",
  "tipo": "inscricao_enviada",
  "ocorrido_em": "2027-04-20T14:31:22-03:00",
  "inscricao": {
    "id": "3655faaf-9885-4422-93ee-63e80ae3bc31",
    "perfil": { "id": "00000000-0000-0000-0000-000000000401", "nome": "Polo São Mateus" }
  },
  "edital": {
    "id": "8144f84a-09d8-457e-a020-7c42d0f7b53d",
    "numero": "901", "ano": 2027,
    "titulo": "Especialização em Informática na Educação (EaD)",
    "unidade": "Centro de Referência em Formação e em Educação a Distância",
    "situacao": "PUBLICADO"
  },
  "candidato": { "cpf": "00000000000", "emails": ["pessoa@exemplo.com"] }
}
```

**Edital atualizado** (`situacao`: `PUBLICADO`, `ENCERRADO` ou `CANCELADO`):

```json
{
  "versao": 1,
  "id_evento": "0a4779dc-55df-5f72-9022-6e04a2f08345",
  "tipo": "edital_atualizado",
  "ocorrido_em": "2027-04-06T00:00:00-03:00",
  "edital": {
    "id": "8144f84a-09d8-457e-a020-7c42d0f7b53d",
    "numero": "901", "ano": 2027,
    "titulo": "Especialização em Informática na Educação (EaD)",
    "unidade": "Centro de Referência em Formação e em Educação a Distância",
    "situacao": "PUBLICADO"
  }
}
```

**Cancelamento, convocação e desfecho** (três eventos distintos, reunidos aqui num array):

```json
[
  { "versao": 1, "id_evento": "b4588b79-7953-52dc-bb3c-6d188102c4c5", "tipo": "inscricao_cancelada",
    "ocorrido_em": "2027-04-20T14:31:59-03:00",
    "inscricao": { "id": "d85dea7f-a2a7-4207-bbfc-a3e28cb9d988" } },
  { "versao": 1, "id_evento": "6c32b254-61d6-5d2a-8423-23ef1e00a191", "tipo": "convocada",
    "ocorrido_em": "2027-06-10T09:00:00-03:00",
    "inscricao": { "id": "37e6798d-93dc-4d8c-a767-7a398a76cb07" },
    "convocacao": { "id": "4f9a7670-8ab1-46c7-9913-6507992b28fb" } },
  { "versao": 1, "id_evento": "1f6f2e50-58a1-5e80-98ac-9a46500076a4", "tipo": "desfecho_da_convocacao",
    "ocorrido_em": "2027-06-12T10:15:00-03:00",
    "inscricao": { "id": "37e6798d-93dc-4d8c-a767-7a398a76cb07" },
    "desfecho": { "id": "6b62681c-5cdd-4941-baf6-1c49b20c9cca",
                  "convocacao_id": "4f9a7670-8ab1-46c7-9913-6507992b28fb",
                  "desfecho_anterior_id": null,
                  "resultado": "ocupou_vaga", "motivo": "aceite" } }
]
```

**Cabeçalhos e respostas:**

```http
X-IfesAds-Cliente: processo-seletivo
X-IfesAds-Timestamp: 1808242320
X-IfesAds-Assinatura: v1=<HMAC-SHA256 em 64 hexadecimais>

202 {"situacao": "aceito"}      evento novo
200 {"situacao": "ja_recebido"} repetição, sem efeito
```

**O que não vai no evento, por requisito:** nome, telefone, nascimento, modalidade de concorrência, **município**, documentos e respostas. Também não vão vagas, período nem limite de inscrições.

Esse evento **nunca deve chegar ao navegador da TV**. O painel recebe só agregados.

### 3.4 Como a inscrição é atribuída a uma campanha

Quem atribui é o Ifes ADS. O GPS não conhece campanha, link rastreado nem UTM.

1. O Ifes ADS registra o contato: campanha → anúncio → pessoa contatada (`SegmentacaoAnuncio`), com o instante do envio.
2. Alguém **liga a campanha ao Edital** na tela do Ifes ADS.
3. Chega `inscricao_enviada`. O Ifes ADS procura o lead pelo **CPF** e, na falta, pelo **e-mail**. Depois descarta esses dados e guarda só o vínculo.
4. A inscrição é atribuída se a pessoa foi contatada pela campanha ligada àquele Edital **antes** de se inscrever.

Os passos 1, 2 e 4 vêm do roteiro de homologação da spec 210, e não da leitura do código do Ifes ADS. No caso de teste, o contato está só como "enviado", sem clique, e a inscrição conta como atribuída.

**Identifica Edital e Perfil?** Sim. O evento traz `edital.id` e `inscricao.perfil`. A ligação da campanha, porém, é com o Edital, e não com o Perfil.

**Orgânica ou do Ifes ADS?** Use três grupos, e não dois:

| Grupo | Significado |
|---|---|
| **Atribuída** | A pessoa recebeu contato da campanha ligada, antes de se inscrever |
| **Sem atribuição** | Nenhum vínculo encontrado. Inclui redes sociais, indicação, parceiros **e** quem usou outro CPF ou e-mail |
| **Desconhecida** | Integração desligada, atrasada, ou inscrição anterior ao marco |

Não chame "sem atribuição" de "orgânica": uma pessoa que viu o post do Ifes no Instagram cairia ali. E atribuída não prova causa: a pessoa contatada poderia se inscrever de qualquer jeito.

A resposta `aceito` **não diz** se havia lead. O GPS não tem como calcular nenhum desses grupos sozinho.

### 3.5 Em que nível cada indicador vale

| Indicador | Mensagem / anúncio | Campanha | Edital | Perfil | Conjunto |
|---|---|---|---|---|---|
| Mensagens enviadas | ✅ base | soma dos anúncios | só se a campanha for ligada a **um** Edital | ❌ | soma por campanha, uma vez cada |
| Pessoas contatadas | sim | ❗ distintas, não some anúncios | idem | ❌ | ❗ distintas |
| Aberturas e cliques | sim | ❗ únicos por pessoa | idem | ❌ | ❗ únicos |
| Inscrições atribuídas | ❓ | sim | sim, cada inscrição uma vez | **sim** | sim, cada inscrição uma vez |
| Taxa de conversão | ❓ | inscritos distintos ÷ contatados distintos | com a mesma ressalva | ❌ sem denominador | ❌ evitar |

**Regras para não duplicar:**

- Uma campanha ligada a dois Editais tem **um** total de envios. Repeti-lo nos dois e somar dobra o número.
- Uma inscrição pode ser atribuível a **duas** campanhas. O total do Edital conta a inscrição uma vez; a soma das campanhas pode passar dele.
- Uma pessoa contatada que se inscreve em três polos gera três inscrições e **uma** pessoa convertida.
- Clique precisa ser **único por pessoa** para virar taxa. Em 07/09/2026, o Ifes ADS media envios, aberturas e cliques, **sem clique único** ❓. O protótipo já escreve "Cliques únicos" e "Aberturas únicas".
- Abertura de e-mail é uma medida imprecisa: alguns programas abrem sozinhos e outros bloqueiam a imagem. Trate como tendência.

### 3.6 Perguntas para a equipe do Ifes ADS

1. Aberturas e cliques já são únicos por pessoa e por campanha?
2. Há prazo máximo entre o contato e a inscrição? O que ocorre com duas campanhas: última, primeira ou ambas?
3. Uma campanha pode ser ligada a mais de um Edital?
4. Se a campanha é ligada depois das inscrições, a atribuição é refeita?
5. A inscrição cancelada sai das atribuídas?
6. Existe endpoint de leitura com esses agregados, por campanha, Edital e Perfil?
7. O clique fica ligado ao contato? Só assim existe "inscritos entre os que clicaram".

---

## 4. Inscrições e indicadores

### 4.1 Quando a inscrição vale

A pessoa abre um rascunho, preenche e **envia**. No envio, o GPS confere período, documentos, declarações, telefone, município (quando pedido) e limite. Então grava instante, protocolo e a versão do Edital que ela aceitou. A partir daí a linha é imutável.

| Estado | Significado | No painel |
|---|---|---|
| `RASCUNHO` | Começou e não enviou | **Não contar.** É sinal operacional, útil à equipe e não à TV |
| `SUBMETIDA` | Enviada, com protocolo | ✅ **É o número protagonista** |
| `CANCELADA` | Enviada e cancelada pela própria pessoa | Não contar. Sai do total |

**Cuidados com as palavras:**

- "Confirmada" pode sugerir que a inscrição foi **aceita**. Deferimento e homologação são atos posteriores (spec 148). Prefira **"inscrições enviadas"** ou "inscrições recebidas pelo GPS". Se a comunicação quiser "confirmada", defina no rodapé: "enviada e com protocolo".
- O e-mail de confirmação (spec 181) é um aviso, e não um estado.
- Uma decisão da comissão sobre CPF repetido pode tornar uma inscrição sem efeito **sem mudar o estado**. O painel continuaria contando. É raro e posterior às inscrições.

### 4.2 Uma pessoa, várias inscrições

- **No Perfil:** uma inscrição não cancelada por conta, garantida pelo banco. Cancelou, pode refazer.
- **No Edital:** quantas forem os Perfis, salvo se o Edital declarar limite (`maxInscricoesPorCandidato`). O 58/2026 limita a 1.
- **Entre Editais:** sem limite.
- **Conta não é pessoa.** Duas contas podem declarar o mesmo CPF, e o GPS trata isso como sinal a conferir.

### 4.3 Quatro grandezas que não se misturam

| Grandeza | O que conta | Fonte | Soma entre Perfis e Editais? |
|---|---|---|---|
| **Inscrições enviadas** | Linhas `SUBMETIDA` | ✅ `Inscricao.status` | **Sim** |
| **Candidatos únicos** | Contas distintas (`identity_subject`); CPFs distintos aproximam melhor a pessoa | ✅ contas por Edital; 🧮 CPFs e conjunto | **Não.** Recalcule a cada nível |
| **Vagas ofertadas** | `immediateVacancies` da versão vigente | ✅ | **Sim** |
| **Meta de captação** | Alvo institucional | 🔧 não existe | Só se definida nos dois níveis |

**Inscrições por vaga.** O GPS já calcula (Visão Geral), e a regra deve ser a mesma no painel:

- Numerador: só inscrições em Perfis **com vaga imediata**. Denominador: as vagas desses Perfis.
- O Edital e o conjunto recalculam a razão dos totais. **Nunca** some nem tire média de razões.
- Perfil só de cadastro de reserva: **"não se aplica"**, nunca 0 nem infinito.
- Com o período aberto, o número é **parcial**.
- O nome correto é "inscrições por vaga". Só vira "candidatos por vaga" dentro de um Perfil, onde cada conta tem uma inscrição.

### 4.4 Evolução no tempo

| Dado | Situação |
|---|---|
| Instante de cada envio (`submitted_at`) | ✅ |
| Série **por dia** e por Edital, e últimas 24 h por Processo | ✅ na Supervisão |
| Série por Perfil, por hora ou por minuto | 🧮 mesma coluna, outra agregação |
| Instante de cada cancelamento (`cancelada_em`) | ✅ |
| Curva fiel ao que a tela mostrou em cada dia | 🧮 envios até o dia **menos** cancelamentos até o dia |
| Comparação com o mesmo curso em ano anterior | 🔧 não há vínculo entre Editais |

A série atual do GPS conta só quem **ainda** está inscrito. Um cancelamento hoje reduz a barra da semana passada. Para a TV isso é aceitável, desde que o gráfico e o total usem a mesma regra.

### 4.5 Em que momento o Edital está

O painel precisa tratar cinco estados do período, lidos da versão vigente e do ato de suspensão: **futuro, aberto, suspenso, encerrado e não designado**. Duas consequências:

- **Prorrogação** vem por Retificação e muda o fim do período. A contagem regressiva deve reler a data.
- **Suspensão** para o recebimento sem encerrar. A tela não pode mostrar contagem regressiva nem parecer quebrada.

---

## 5. Alcance territorial

### 5.1 O que existe

| Dado | Onde | Quando existe |
|---|---|---|
| Município, UF e **código IBGE** | ✅ `Inscricao.residencia_*` | Edital que pergunta o município **na inscrição** |
| Município e UF em **texto**, sem código | ✅ Requerimento de Matrícula | Edital que pede o Requerimento na inscrição. O código sai da lista oficial 🧮 |
| Nenhum | — | Edital que não pergunta (**o padrão**) |

A lista oficial do IBGE já está no GPS: 5.571 municípios, 78 no Espírito Santo.

### 5.2 Obrigatório, opcional ou inexistente

- A escolha é **do Edital**, feita **antes** da publicação, e **não se retifica**. Um Edital já publicado com "Não" nunca terá mapa.
- Quando pergunta, a pessoa **precisa responder**, e há três respostas válidas: um município, "Moro fora do Brasil" ou "Prefiro não informar".
- Se vazio, quer dizer que **não foi perguntado**. É diferente de "prefere não informar".
- O endereço pedido só na **convocação** não serve à captação: alcança só quem foi chamado.

### 5.3 Agregação e exibição

- **Por Edital e por Perfil:** ✅ o Relatório do Edital já faz as duas, e as linhas somam o total de inscrições.
- **Por conjunto de Editais:** 🧮 possível, mas parcial. Diga a cobertura: "2 de 4 seleções informam o município".
- **Mapa e tempo real:** 🔧 a spec 205 deixou mapa fora do escopo.

| Situação | Como tratar |
|---|---|
| Outro estado | Contar normalmente. Lista ao lado do mapa do ES: "Teixeira de Freitas/BA" |
| Fora do Brasil | Linha própria |
| Prefere não informar | Linha própria, sem tom negativo |
| Não identificado | Só com texto do Requerimento que não casou com a lista |
| Menos de 5 no recorte | Somar em "Outras localidades", **sem nomear** |
| Edital que não pergunta | Esconder o mapa. Não mostrar um mapa zerado |

**O ponto sensível.** O relatório atual é lido por quem gere o certame. A TV fica num corredor. Num polo pequeno, "+1 · Montanha" às 14h32 pode apontar uma pessoa. Recomendo:

1. No acontecimento ao vivo, dizer o município só se ele já tiver 5 ou mais inscrições **naquele recorte**.
2. Mostrar "44 municípios alcançados" como número, sem nomear os pequenos.
3. Levar a exibição pública ao encarregado de dados. A finalidade informada ao candidato é "conhecer a distribuição geográfica dos inscritos", e essa consulta já está pendente para a spec 205.

---

## 6. Dicionário de indicadores

| Indicador | Significado | Fonte e regra | Níveis | Situação |
|---|---|---|---|---|
| **Inscrições enviadas** | Inscrições válidas agora | `COUNT` com `status = SUBMETIDA`; soma livre | Todos | ✅ |
| **Enviadas hoje / 24 h** | Ritmo | `submitted_at` no dia de Brasília ou em 24 h | Todos | ✅ 24 h por Processo; 🧮 demais |
| **Candidatos únicos** | Pessoas, aproximadas | Distintos por conta ou CPF; recalcular em cada nível | Edital, conjunto | ✅ conta por Edital; 🧮 demais |
| **Vagas imediatas** | Oferta publicada | `immediateVacancies` da versão vigente; soma | Todos | ✅ |
| **Cadastro de reserva** | Oferta sem número | `reserveType`; mostrar "CR", nunca 0 | Perfil, Edital | ✅ |
| **Inscrições por vaga** | Procura | Totais elegíveis ÷ vagas; "não se aplica" sem vaga | Todos | ✅ |
| **Tempo restante** | Até o fim das inscrições | `endAt` do período vigente; oculto se suspenso | Edital, Perfil | ✅ |
| **Meta** | Alvo da equipe | Cadastro novo; inscrições ÷ meta | Edital, Perfil | 🔧 |
| **Municípios alcançados** | Municípios distintos | Distintos por código IBGE; não somar entre recortes | Todos, com cobertura | 🧮 |
| **Inscrições por município** | Origem | Agrupar por IBGE; mínimo de 5 para nomear | Edital, Perfil | ✅ relatório; 🧮 painel |
| **Inscrições atribuídas** | Pessoa contatada antes de se inscrever | Ifes ADS; cada inscrição uma vez | Edital, Perfil, campanha | ❓ exige leitura no Ifes ADS |
| **Sem atribuição** | Sem vínculo com campanha | Enviadas − atribuídas, com as duas fontes no mesmo instante | Edital, Perfil | 🔧 |
| **Mensagens enviadas** | Volume da campanha | Ifes ADS | Campanha | ❓ |
| **Aberturas e cliques** | Engajamento | Ifes ADS; únicos por pessoa para virar taxa | Campanha | ❓ |
| **Conversão da campanha** | Pessoas inscritas ÷ pessoas contatadas | Distintos nos dois lados | Campanha | ❓ |
| **Vagas aceitas** | Convocação aceita | Desfecho vigente. **Não é matrícula**: o GPS não a registra | Edital, Perfil | 🧮 depois da captação |

---

## 7. Recomendação para os painéis

### 7.1 Princípio

**Cada número grande é gente que decidiu estudar.** O painel responde a três perguntas, nesta ordem: quantas pessoas estão chegando, de onde vêm e que oportunidade as espera. A campanha explica parte da resposta e fica em segundo plano.

### 7.2 O que mostrar em cada nível

**Nível 1 — Seleções abertas**

- **Protagonista:** total de inscrições enviadas no conjunto, com o ritmo de hoje.
- **Apoio:** seleções abertas, vagas ofertadas e municípios alcançados com a cobertura.
- **Corpo:** um cartão por Edital, com nome do curso, inscrições, vagas e dias restantes.
- **Não mostrar:** meta somada, funil de e-mail e ranking entre unidades.

**Nível 2 — Uma seleção**

- **Protagonista:** inscrições do Edital e tempo restante.
- **Corpo:** distribuição entre cursos ou polos, na **ordem do Edital**, com inscrições e vagas de cada um.
- **Território:** mapa, só se o Edital perguntou.
- **Campanha:** uma faixa discreta: "188 inscrições de pessoas contatadas pelo Ifes ADS".

**Nível 3 — Um curso ou polo**

- **Protagonista:** inscrições em tempo real.
- **Corpo:** curva acumulada, meta (se houver) e municípios com 5 ou mais.
- **Atribuição:** só as inscrições atribuídas àquele Perfil. **Sem** envios, aberturas e cliques.

### 7.3 O que pode ser consolidado

| Pode somar | Precisa recalcular | Não consolidar |
|---|---|---|
| Inscrições enviadas, vagas, inscrições atribuídas (distintas) | Candidatos únicos, razão por vaga, municípios alcançados, taxas | Metas de naturezas diferentes, envios repetidos por Edital, percentuais |

### 7.4 Portes diferentes e seleções simultâneas

| Situação | Tratamento |
|---|---|
| **1 Perfil** | Uma tela só, com o conteúdo do nível 3 |
| **2 a 8 Perfis** | Todos visíveis |
| **9 ou mais** | Páginas com rodízio. Não cortar em "top 5", que apagaria os polos pequenos |
| **1 a 6 Editais** | Mosaico fixo |
| **7 ou mais** | Rodízio, com mais tempo para o que encerra em breve |
| **Tamanhos muito diferentes** | Cada Edital na própria escala. Uma barra comum faria 6 vagas sumirem ao lado de 2.719 |
| **Zero inscrições** | "Inscrições abertas até 30/04", com o link. Sem alarme |
| **Só cadastro de reserva** | "Cadastro de reserva" no lugar das vagas, sem razão |
| **Suspenso** | Selo "Inscrições suspensas", total mantido, sem contagem regressiva |
| **Nenhum Edital aberto** | Próximas aberturas e, com cuidado nas palavras, vagas já aceitas |

### 7.5 Comemorar sem virar jogo

O primeiro protótipo tinha "TRIPLA!", contador de combo, fanfarra e torcida. A versão seguinte já os retirou, e é melhor que não voltem. Também evite roleta de números, moedas, sequências, medalhas e placar entre polos.

- **Cada inscrição:** o número avança com um movimento curto e uma frase humana, como "Mais uma pessoa a caminho do Polo São Mateus".
- **Marcos que merecem pausa:** a primeira inscrição da seleção, uma inscrição para cada vaga, cada centena, a meta e o último dia.
- **"Uma inscrição para cada vaga"** é um marco que o GPS sustenta sem cadastro de meta. Fica melhor quando dito por curso ou polo.
- **No pico, agrupe:** "+14 na última hora". Uma animação por inscrição viraria ruído.
- **Cancelamento:** corrija o número em silêncio. E não comemore de novo a meta que caiu e voltou.
- **Som:** desligado por padrão. É um espaço de trabalho.
- **Nunca:** nome, iniciais, protocolo, cota, idade ou horário exato junto do município.

### 7.6 Tempo real: o caminho técnico

| Fato | Consequência |
|---|---|
| O GPS não tem WebSocket nem SSE, e o manual prevê **5 workers síncronos** | Uma conexão aberta por TV ocuparia um worker inteiro. **Prefira consulta periódica** (5 a 10 s) com cache |
| Não há endpoint de agregados de inscrição | 🔧 Criar leitura única, com ETag, sem dado pessoal |
| O panorama exige login de Gestor (`visao:consultar`) | 🔧 A TV precisa de credencial própria, só de leitura e revogável |
| A API pública já entrega a versão vigente: Perfis, vagas e cronograma | ✅ `GET /api/v1/public/editais/<id>/versao-vigente` |
| O Ifes ADS recebe em 1 a 3 minutos | A atribuição chega **depois** da inscrição. Não exija os dois números iguais |

**Onde montar o painel:**

| Opção | A favor | Contra |
|---|---|---|
| **A. O GPS serve os agregados; o painel compõe com o Ifes ADS** (recomendada) | Tempo real de verdade, dado pessoal não circula, uma regra por número | Um endpoint novo em cada sistema |
| B. Tudo no Ifes ADS, com eventos e API pública | Aproveita o que está pronto | Sem município, atraso de minutos, depende do marco |
| C. Tudo no GPS | Uma fonte | Exigiria campanha dentro do GPS, contra o desenho da 210 |

O painel deve viver sem o Ifes ADS: se ele cair, a faixa da campanha some e as inscrições continuam.

### 7.7 O que ainda não existe

| Necessidade | Quem decide |
|---|---|
| Cadastro de **meta**: valor, nível, autor e data | Quem responde pela captação |
| **Lista de Editais** que entram na central (só estudantes) | Quem responde pela captação |
| Endpoint de agregados e credencial da TV | Spec nova no GPS |
| Leitura de atribuição por Edital e Perfil | Equipe do Ifes ADS |
| Exibição pública de município | Encarregado de dados |
| Mostrar a **procura parcial** em público durante as inscrições (pode influir na escolha do polo) | Instituição |
| Ligar a integração 210 | Encarregado, política de privacidade e homologação |
| Pergunta do município marcada "Sim" nos próximos Editais | Quem elabora o Edital, **antes** de publicar |

---

## 8. Ajustes no protótipo atual

Lidas duas versões de `painel-ifes-ads-gps.html`, de 23/12/2026.

| Hoje | Ajuste |
|---|---|
| Uma campanha é a tela inteira | Edital e Perfil no centro; campanha como faixa |
| "Inscrições confirmadas" | "Inscrições enviadas", ou definir o termo |
| `ingest` só aceita `count` ≥ 1 | Aceitar cancelamento e a correção por novo retrato |
| Quatro contadores sobem juntos na simulação | Inscrição sem clique é normal; separar as fontes |
| "12,7% dos que clicaram" | Remover até existir clique único ligado à inscrição |
| "Cliques únicos", "Aberturas únicas" | Confirmar no Ifes ADS |
| Meta editável na própria TV | Meta vinda do servidor, com autor |
| "Serra · ES" em cada inscrição | Só com `localidade.nomeavel = true` |
| Mapa sempre presente | Aparece só se `territorio.situacao` permitir |
| Sem período | Acrescentar aberto, suspenso, encerrado e prorrogado |

O código de município do protótipo (`municipalityCode: "3205002"`) já é o mesmo formato do GPS.

---

## 9. Dados fictícios para o protótipo

Formato **proposto**: nenhum endpoint entrega isto hoje. Os nomes seguem o contrato da integração, e as regras são as deste relatório. Editais, números e campanhas são inventados; os códigos IBGE são reais. As somas foram conferidas por script.

**Convenções:** `situacao` diz por que um bloco falta, e `null` nunca vira zero. `parcial: true` indica período aberto. `nomeavel: false` manda omitir o município.

### 9.1 Nível 1: seleções em andamento

Repare: o cadastro de reserva entra no total (1.975) e fica fora da razão (1.788 ÷ 806). Os CPFs distintos (1.858) são menos que a soma das contas.

```json
{
  "versao_esquema": 1,
  "dados_ficticios": true,
  "nivel": "visao_geral",
  "lido_em": "2027-04-20T14:32:10-03:00",
  "fontes": {"gps": {"situacao": "atualizada", "lida_em": "2027-04-20T14:32:10-03:00"}, "ifes_ads": {"situacao": "atualizada", "lida_em": "2027-04-20T14:31:05-03:00"}},
  "criterio_do_conjunto": "Editais publicados, de captação de estudantes, com período aberto ou suspenso",
  "totais": {
    "editais_abertos": 3,
    "editais_suspensos": 1,
    "perfis_ofertados": 16,
    "inscricoes_enviadas": 1975,
    "cpfs_distintos": 1858,
    "vagas_imediatas": 806,
    "inscricoes_por_vaga": {"valor": 2.2, "numerador": 1788, "denominador": 806, "parcial": true},
    "enviadas_hoje": 186
  },
  "territorio": {"situacao": "parcial", "editais_que_perguntam": 2, "editais_que_nao_perguntam": 2, "base_inscricoes": 755, "municipios_alcancados": 47},
  "editais": [
    {
      "id": "81167fcc-3328-59ef-aafa-a7b61a02d195",
      "numero": "901",
      "ano": 2027,
      "titulo": "Especialização em Informática na Educação (EaD)",
      "unidade": "Cefor",
      "periodo": {"estado": "aberto", "inicio": "2027-04-06T00:00:00-03:00", "fim": "2027-05-05T23:59:00-03:00"},
      "perfis_ofertados": 7,
      "tem_cadastro_de_reserva": true,
      "vagas_imediatas": 280,
      "inscricoes_enviadas": 612,
      "contas_distintas": 571,
      "enviadas_hoje": 41,
      "inscricoes_por_vaga": {"valor": 2.2, "numerador": 612, "denominador": 280, "parcial": true},
      "pergunta_municipio": true,
      "inscricoes_atribuidas": 188
    },
    {
      "id": "ea0b6f3a-55dd-5c1c-95b3-d67aee660585",
      "numero": "902",
      "ano": 2027,
      "titulo": "Cursos de Formação Inicial e Continuada (unificado)",
      "unidade": "Cefor",
      "periodo": {"estado": "aberto", "inicio": "2027-04-12T00:00:00-03:00", "fim": "2027-04-22T23:59:00-03:00"},
      "perfis_ofertados": 3,
      "tem_cadastro_de_reserva": true,
      "vagas_imediatas": 520,
      "inscricoes_enviadas": 1033,
      "contas_distintas": 1033,
      "enviadas_hoje": 126,
      "inscricoes_por_vaga": {"valor": 2.0, "numerador": 1033, "denominador": 520, "parcial": true},
      "pergunta_municipio": false,
      "inscricoes_atribuidas": null
    },
    {
      "id": "1ac409f8-e67a-5df4-bbc7-6af1a5105a2a",
      "numero": "903",
      "ano": 2027,
      "titulo": "Técnico em Multimeios Didáticos – Vagas remanescentes",
      "unidade": "Cefor",
      "periodo": {"estado": "aberto", "inicio": "2027-04-15T00:00:00-03:00", "fim": "2027-04-30T23:59:00-03:00"},
      "perfis_ofertados": 1,
      "tem_cadastro_de_reserva": true,
      "vagas_imediatas": 6,
      "inscricoes_enviadas": 143,
      "contas_distintas": 143,
      "enviadas_hoje": 19,
      "inscricoes_por_vaga": {"valor": 23.8, "numerador": 143, "denominador": 6, "parcial": true},
      "pergunta_municipio": true,
      "inscricoes_atribuidas": 97
    },
    {
      "id": "a925edcc-7d22-54d7-b0ff-fd40414766c2",
      "numero": "904",
      "ano": 2027,
      "titulo": "Técnico em Secretaria Escolar – Cadastro de reserva",
      "unidade": "Cefor",
      "periodo": {"estado": "suspenso", "inicio": "2027-04-01T00:00:00-03:00", "fim": "2027-04-28T23:59:00-03:00", "suspensa_desde": "2027-04-19T17:00:00-03:00"},
      "perfis_ofertados": 5,
      "tem_cadastro_de_reserva": true,
      "vagas_imediatas": 0,
      "inscricoes_enviadas": 187,
      "contas_distintas": 179,
      "enviadas_hoje": 0,
      "inscricoes_por_vaga": {"valor": null, "motivo": "sem_vaga_imediata"},
      "pergunta_municipio": false,
      "inscricoes_atribuidas": null
    }
  ]
}
```

### 9.2 Nível 2: um Edital com sete polos

```json
{
  "versao_esquema": 1,
  "dados_ficticios": true,
  "nivel": "edital",
  "lido_em": "2027-04-20T14:32:10-03:00",
  "fontes": {"gps": {"situacao": "atualizada", "lida_em": "2027-04-20T14:32:10-03:00"}, "ifes_ads": {"situacao": "atualizada", "lida_em": "2027-04-20T14:31:05-03:00"}},
  "edital": {
    "id": "81167fcc-3328-59ef-aafa-a7b61a02d195",
    "numero": "901",
    "ano": 2027,
    "titulo": "Especialização em Informática na Educação (EaD)",
    "unidade": "Cefor",
    "periodo": {"estado": "aberto", "inicio": "2027-04-06T00:00:00-03:00", "fim": "2027-05-05T23:59:00-03:00"},
    "limite_de_inscricoes_por_candidato": null,
    "pergunta_municipio": true
  },
  "totais": {
    "inscricoes_enviadas": 612,
    "contas_distintas": 571,
    "vagas_imediatas": 280,
    "tem_cadastro_de_reserva": true,
    "inscricoes_por_vaga": {"valor": 2.2, "numerador": 612, "denominador": 280, "parcial": true},
    "enviadas_hoje": 41,
    "canceladas_pela_titular": 17,
    "inscricoes_sem_perfil_vigente": 0
  },
  "perfis": [
    {
      "id": "56bc7ec5-fc39-5772-b35d-9310612b2c75",
      "codigo": "P01",
      "nome": "Polo Bom Jesus do Norte",
      "localidade": "",
      "vagas_imediatas": 40,
      "cadastro_de_reserva": "ILIMITADO",
      "inscricoes_enviadas": 48,
      "inscricoes_por_vaga": {"valor": 1.2, "numerador": 48, "denominador": 40, "parcial": true},
      "meta": 60,
      "inscricoes_atribuidas": 14
    },
    {
      "id": "74a3a724-9671-555c-8c6f-e099146ffbde",
      "codigo": "P02",
      "nome": "Polo Iúna",
      "localidade": "",
      "vagas_imediatas": 40,
      "cadastro_de_reserva": "ILIMITADO",
      "inscricoes_enviadas": 61,
      "inscricoes_por_vaga": {"valor": 1.5, "numerador": 61, "denominador": 40, "parcial": true},
      "meta": 60,
      "inscricoes_atribuidas": 19
    },
    {
      "id": "553c687a-da67-5410-9934-e548eccd494c",
      "codigo": "P03",
      "nome": "Polo Montanha",
      "localidade": "",
      "vagas_imediatas": 40,
      "cadastro_de_reserva": "ILIMITADO",
      "inscricoes_enviadas": 39,
      "inscricoes_por_vaga": {"valor": 1.0, "numerador": 39, "denominador": 40, "parcial": true},
      "meta": 60,
      "inscricoes_atribuidas": 9
    },
    {
      "id": "d0ba7378-b173-5771-8909-b2544232395c",
      "codigo": "P04",
      "nome": "Polo Piúma",
      "localidade": "",
      "vagas_imediatas": 40,
      "cadastro_de_reserva": "ILIMITADO",
      "inscricoes_enviadas": 97,
      "inscricoes_por_vaga": {"valor": 2.4, "numerador": 97, "denominador": 40, "parcial": true},
      "meta": 100,
      "inscricoes_atribuidas": 31
    },
    {
      "id": "83100aa7-2437-5a0a-97e9-800651c5265c",
      "codigo": "P05",
      "nome": "Polo Santa Leopoldina",
      "localidade": "",
      "vagas_imediatas": 40,
      "cadastro_de_reserva": "ILIMITADO",
      "inscricoes_enviadas": 72,
      "inscricoes_por_vaga": {"valor": 1.8, "numerador": 72, "denominador": 40, "parcial": true},
      "meta": 80,
      "inscricoes_atribuidas": 22
    },
    {
      "id": "479fbb4c-3c78-5276-b847-650dfc42ca3e",
      "codigo": "P06",
      "nome": "Polo São Mateus",
      "localidade": "",
      "vagas_imediatas": 40,
      "cadastro_de_reserva": "ILIMITADO",
      "inscricoes_enviadas": 164,
      "inscricoes_por_vaga": {"valor": 4.1, "numerador": 164, "denominador": 40, "parcial": true},
      "meta": 200,
      "inscricoes_atribuidas": 52
    },
    {
      "id": "ec9de925-8c1e-5a3f-a11c-8435045dcfbe",
      "codigo": "P07",
      "nome": "Polo Vargem Alta",
      "localidade": "",
      "vagas_imediatas": 40,
      "cadastro_de_reserva": "ILIMITADO",
      "inscricoes_enviadas": 131,
      "inscricoes_por_vaga": {"valor": 3.3, "numerador": 131, "denominador": 40, "parcial": true},
      "meta": 140,
      "inscricoes_atribuidas": 41
    }
  ],
  "meta": {"valor": 700, "unidade": "inscricoes_enviadas", "origem": "painel"},
  "territorio": {
    "situacao": "disponivel",
    "origem": "inscricao",
    "minimo_para_nomear": 5,
    "base_inscricoes": 612,
    "municipios_alcancados": 39,
    "municipios": [
      {"codigo_ibge": "3204906", "municipio": "São Mateus", "uf": "ES", "inscricoes": 96},
      {"codigo_ibge": "3205036", "municipio": "Vargem Alta", "uf": "ES", "inscricoes": 68},
      {"codigo_ibge": "3204203", "municipio": "Piúma", "uf": "ES", "inscricoes": 57},
      {"codigo_ibge": "3201209", "municipio": "Cachoeiro de Itapemirim", "uf": "ES", "inscricoes": 49},
      {"codigo_ibge": "3204500", "municipio": "Santa Leopoldina", "uf": "ES", "inscricoes": 41},
      {"codigo_ibge": "3203007", "municipio": "Iúna", "uf": "ES", "inscricoes": 38},
      {"codigo_ibge": "3205002", "municipio": "Serra", "uf": "ES", "inscricoes": 34},
      {"codigo_ibge": "3205309", "municipio": "Vitória", "uf": "ES", "inscricoes": 31},
      {"codigo_ibge": "3201100", "municipio": "Bom Jesus do Norte", "uf": "ES", "inscricoes": 27},
      {"codigo_ibge": "3203502", "municipio": "Montanha", "uf": "ES", "inscricoes": 25},
      {"codigo_ibge": "3203205", "municipio": "Linhares", "uf": "ES", "inscricoes": 22},
      {"codigo_ibge": "3205200", "municipio": "Vila Velha", "uf": "ES", "inscricoes": 19},
      {"codigo_ibge": "2931350", "municipio": "Teixeira de Freitas", "uf": "BA", "inscricoes": 14},
      {"codigo_ibge": "3301009", "municipio": "Campos dos Goytacazes", "uf": "RJ", "inscricoes": 11}
    ],
    "outras_localidades": 47,
    "fora_do_brasil": 2,
    "prefere_nao_informar": 31,
    "nao_identificado": 0
  },
  "campanhas": [
    {
      "id": "campanha-ficticia-1",
      "titulo": "Volte a estudar no Ifes",
      "editais_ligados": ["81167fcc-3328-59ef-aafa-a7b61a02d195"],
      "mensagens_enviadas": 12480,
      "aberturas": 4655,
      "cliques": 752,
      "aberturas_e_cliques_sao_unicos": null,
      "inscricoes_atribuidas": 188,
      "criterio_de_atribuicao": "contato_enviado_antes_da_inscricao"
    }
  ],
  "origem_das_inscricoes": {"atribuidas": 188, "sem_atribuicao": 424, "observacao": "sem_atribuicao não é o mesmo que orgânica"}
}
```

### 9.3 Nível 3: um polo

```json
{
  "versao_esquema": 1,
  "dados_ficticios": true,
  "nivel": "perfil",
  "lido_em": "2027-04-20T14:32:10-03:00",
  "fontes": {"gps": {"situacao": "atualizada", "lida_em": "2027-04-20T14:32:10-03:00"}, "ifes_ads": {"situacao": "atualizada", "lida_em": "2027-04-20T14:31:05-03:00"}},
  "edital": {"id": "81167fcc-3328-59ef-aafa-a7b61a02d195", "numero": "901", "ano": 2027, "titulo": "Especialização em Informática na Educação (EaD)"},
  "perfil": {"id": "479fbb4c-3c78-5276-b847-650dfc42ca3e", "codigo": "P06", "nome": "Polo São Mateus", "localidade": "", "vagas_imediatas": 40, "cadastro_de_reserva": "ILIMITADO"},
  "totais": {
    "inscricoes_enviadas": 164,
    "contas_distintas": 164,
    "inscricoes_por_vaga": {"valor": 4.1, "numerador": 164, "denominador": 40, "parcial": true},
    "enviadas_hoje": 6,
    "enviadas_ultimas_24h": 13,
    "canceladas_pela_titular": 5
  },
  "meta": {"valor": 200, "unidade": "inscricoes_enviadas", "origem": "painel", "percentual": 82},
  "serie_diaria": [
    {"dia": "2027-04-06", "enviadas": 9, "acumulado": 9},
    {"dia": "2027-04-07", "enviadas": 14, "acumulado": 23},
    {"dia": "2027-04-08", "enviadas": 11, "acumulado": 34},
    {"dia": "2027-04-09", "enviadas": 6, "acumulado": 40},
    {"dia": "2027-04-10", "enviadas": 5, "acumulado": 45},
    {"dia": "2027-04-11", "enviadas": 12, "acumulado": 57},
    {"dia": "2027-04-12", "enviadas": 15, "acumulado": 72},
    {"dia": "2027-04-13", "enviadas": 13, "acumulado": 85},
    {"dia": "2027-04-14", "enviadas": 10, "acumulado": 95},
    {"dia": "2027-04-15", "enviadas": 7, "acumulado": 102},
    {"dia": "2027-04-16", "enviadas": 8, "acumulado": 110},
    {"dia": "2027-04-17", "enviadas": 17, "acumulado": 127},
    {"dia": "2027-04-18", "enviadas": 19, "acumulado": 146},
    {"dia": "2027-04-19", "enviadas": 12, "acumulado": 158},
    {"dia": "2027-04-20", "enviadas": 6, "acumulado": 164}
  ],
  "territorio": {
    "situacao": "disponivel",
    "origem": "inscricao",
    "minimo_para_nomear": 5,
    "base_inscricoes": 164,
    "municipios_alcancados": 14,
    "municipios": [
      {"codigo_ibge": "3204906", "municipio": "São Mateus", "uf": "ES", "inscricoes": 71},
      {"codigo_ibge": "3203056", "municipio": "Jaguaré", "uf": "ES", "inscricoes": 19},
      {"codigo_ibge": "3201605", "municipio": "Conceição da Barra", "uf": "ES", "inscricoes": 16},
      {"codigo_ibge": "3203205", "municipio": "Linhares", "uf": "ES", "inscricoes": 13},
      {"codigo_ibge": "3203908", "municipio": "Nova Venécia", "uf": "ES", "inscricoes": 11},
      {"codigo_ibge": "2931350", "municipio": "Teixeira de Freitas", "uf": "BA", "inscricoes": 9},
      {"codigo_ibge": "3204054", "municipio": "Pedro Canário", "uf": "ES", "inscricoes": 7}
    ],
    "outras_localidades": 11,
    "fora_do_brasil": 0,
    "prefere_nao_informar": 7,
    "nao_identificado": 0
  },
  "origem_das_inscricoes": {"atribuidas": 52, "sem_atribuicao": 112, "por_campanha": [{"id": "campanha-ficticia-1", "inscricoes_atribuidas": 52}]},
  "engajamento_da_campanha": {"situacao": "nao_se_aplica", "motivo": "envios, aberturas e cliques são da campanha, e não do perfil"}
}
```

### 9.4 Acontecimentos ao vivo

O painel guarda a última `sequencia` e pede o que veio depois. **Os totais do servidor mandam**: a TV não soma por conta própria. Ao reconectar com muitos itens acumulados, atualize os números sem celebrar um a um.

```json
{
  "versao_esquema": 1,
  "dados_ficticios": true,
  "desde": 88119,
  "ate": 88123,
  "acontecimentos": [
    {
      "sequencia": 88120,
      "tipo": "inscricao_enviada",
      "ocorrido_em": "2027-04-20T14:31:22-03:00",
      "edital_id": "81167fcc-3328-59ef-aafa-a7b61a02d195",
      "perfil_id": "479fbb4c-3c78-5276-b847-650dfc42ca3e",
      "localidade": {"nomeavel": true, "municipio": "São Mateus", "uf": "ES"},
      "total_do_perfil": 164,
      "total_do_edital": 612
    },
    {
      "sequencia": 88121,
      "tipo": "inscricao_enviada",
      "ocorrido_em": "2027-04-20T14:31:48-03:00",
      "edital_id": "81167fcc-3328-59ef-aafa-a7b61a02d195",
      "perfil_id": "479fbb4c-3c78-5276-b847-650dfc42ca3e",
      "localidade": {"nomeavel": false},
      "total_do_perfil": 165,
      "total_do_edital": 613
    },
    {
      "sequencia": 88122,
      "tipo": "inscricao_cancelada",
      "ocorrido_em": "2027-04-20T14:31:59-03:00",
      "edital_id": "81167fcc-3328-59ef-aafa-a7b61a02d195",
      "perfil_id": "479fbb4c-3c78-5276-b847-650dfc42ca3e",
      "total_do_perfil": 164,
      "total_do_edital": 612
    },
    {
      "sequencia": 88123,
      "tipo": "periodo_mudou",
      "ocorrido_em": "2027-04-20T14:32:05-03:00",
      "edital_id": "1ac409f8-e67a-5df4-bbc7-6af1a5105a2a",
      "periodo": {"estado": "aberto", "fim": "2027-05-07T23:59:00-03:00"},
      "motivo": "prorrogado_por_retificacao"
    }
  ]
}
```

---

## 10. Referências

**Especificações**

| Tema | Onde |
|---|---|
| Eventos ao Ifes ADS: contrato, decisões, roteiro de homologação | [contrato v1](../specs/210-eventos-de-conversao-ao-ifes-ads/contracts/ifes-ads-eventos.md) · [spec 210](../specs/210-eventos-de-conversao-ao-ifes-ads/spec.md) · [research](../specs/210-eventos-de-conversao-ao-ifes-ads/research.md) · [quickstart](../specs/210-eventos-de-conversao-ao-ifes-ads/quickstart.md) (§7.4 e §7.5: atribuição) |
| Município do candidato | [spec 205](../specs/205-municipio-do-candidato/spec.md) · [parecer](parecer-localizacao-do-candidato-2026-12-22.md) |
| Vagas, inscrições e razão | [spec 040](../specs/040-visao-institucional-dos-processos/spec.md) · [spec 041](../specs/041-perfil-na-visao-institucional/spec.md) |
| Relatórios e privacidade (menos de 5) | [spec 099](../specs/099-relatorio-do-edital/spec.md) · [spec 100](../specs/100-relatorio-consolidado/spec.md) |
| Cancelamento, suspensão, homologação | [spec 190](../specs/190-cancelamento-da-inscricao/spec.md) · [spec 194](../specs/194-suspensao-das-inscricoes/spec.md) · [spec 148](../specs/148-publicacao-e-homologacao-das-inscricoes/spec.md) |
| Por que não há natureza do Edital | [spec 029](../specs/029-requerimento-de-matricula/spec.md), decisão D-002 |
| Editais reais | [avaliação de 12/09](avaliacao-de-capacidade-editais-2026-09-12.md) · [achados](achados-editais-externos.md) |

**Código** (em `backend/processo_seletivo/`)

| Conclusão | Arquivo |
|---|---|
| Processo e Edital; limite de inscrições; pergunta do município | [processos/models.py:6](../backend/processo_seletivo/processos/models.py#L6), [:35](../backend/processo_seletivo/processos/models.py#L35), [:63](../backend/processo_seletivo/processos/models.py#L63), [:100](../backend/processo_seletivo/processos/models.py#L100) |
| Perfil, Modalidade e quadro de vagas | [editais/models/perfis.py:9](../backend/processo_seletivo/editais/models/perfis.py#L9), [:145](../backend/processo_seletivo/editais/models/perfis.py#L145), [:161](../backend/processo_seletivo/editais/models/perfis.py#L161) |
| Vagas lidas do publicado | [editais/domain/quadro.py:183](../backend/processo_seletivo/editais/domain/quadro.py#L183) |
| Estados, residência e unicidade da inscrição | [inscricoes/models.py:25](../backend/processo_seletivo/inscricoes/models.py#L25), [:62](../backend/processo_seletivo/inscricoes/models.py#L62), [:108](../backend/processo_seletivo/inscricoes/models.py#L108) |
| Cancelamento | [inscricoes/models.py:195](../backend/processo_seletivo/inscricoes/models.py#L195) |
| O envio e o limite | [inscricoes/application/submissao.py:193](../backend/processo_seletivo/inscricoes/application/submissao.py#L193), [:378](../backend/processo_seletivo/inscricoes/application/submissao.py#L378) |
| Período e recebimento | [inscricoes/domain/periodo.py:63](../backend/processo_seletivo/inscricoes/domain/periodo.py#L63), [:138](../backend/processo_seletivo/inscricoes/domain/periodo.py#L138) |
| Contagem, razão e consolidado | [interface/visao_geral.py:472](../backend/processo_seletivo/interface/visao_geral.py#L472), [:510](../backend/processo_seletivo/interface/visao_geral.py#L510), [:695](../backend/processo_seletivo/interface/visao_geral.py#L695) |
| Últimas 24 h e série diária | [interface/supervisao.py:351](../backend/processo_seletivo/interface/supervisao.py#L351), [:426](../backend/processo_seletivo/interface/supervisao.py#L426) |
| Contas distintas e mínimo de 5 | [interface/relatorio_do_edital.py:630](../backend/processo_seletivo/interface/relatorio_do_edital.py#L630), [:115](../backend/processo_seletivo/interface/relatorio_do_edital.py#L115) |
| Distribuição geográfica | [interface/distribuicao_geografica.py:138](../backend/processo_seletivo/interface/distribuicao_geografica.py#L138) |
| Onde se pergunta o município | [editais/domain/residencia.py:25](../backend/processo_seletivo/editais/domain/residencia.py#L25) |
| Lista do IBGE | [shared/municipios.py](../backend/processo_seletivo/shared/municipios.py) |
| CPF declarado e não único | [identidade/models.py:35](../backend/processo_seletivo/identidade/models.py#L35) |
| Montagem e descoberta dos eventos | [integracao_ifes_ads/application/conteudo.py:121](../backend/processo_seletivo/integracao_ifes_ads/application/conteudo.py#L121), [descoberta.py:140](../backend/processo_seletivo/integracao_ifes_ads/application/descoberta.py#L140) |
| API pública da versão vigente | [publicacoes/api/public_views.py:127](../backend/processo_seletivo/publicacoes/api/public_views.py#L127) |
| Permissão do panorama | [interface/identidade.py:123](../backend/processo_seletivo/interface/identidade.py#L123) |
| Modelos com as vagas dos exemplos | [editais/referencia/modelos/](../backend/processo_seletivo/editais/referencia/modelos/) |
| Workers síncronos | [implantação em produção:1481](implantacao-em-producao-ubuntu.md#L1481) |

**Fora do repositório:** informação do usuário, de 07/09/2026, de onde vem a ausência de clique único, e as duas versões do protótipo do painel (23/12/2026).
