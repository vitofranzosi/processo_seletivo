# Biblioteca inicial de Modelos de Edital, a partir do acervo do Cefor

*16/12/2026, sobre a `main` em `6d9fcb3b`. Pesquisa, extração, curadoria, construção e validação.
**Nada do produto foi alterado**: este trabalho usa a importação (`183`), a composição e a biblioteca
(`188`) como estão. A única mudança fora desta pasta é uma entrada no `.claude/launch.json`.*

## O resultado, em uma página

- **254 publicações inventariadas** nas seis áreas do portal do Cefor, de 2015 a 2026, com 4.943
  documentos classificados; 227 editais obtidos em PDF com texto.
- **53 editais lidos inteiros**, com ficha na matriz comparativa. Deles saem **13 famílias**: nove
  de seleção de pessoas para vagas e quatro que não são (auxílio, eleição, propostas, banca).
- **8 editais de referência extraídos** no contrato oficial da importação, pela skill do GPS, e
  **conferidos contra o PDF por um segundo leitor**: três "fiéis" e cinco "fiéis com ressalvas",
  nenhum com valor inventado.
- **8 modelos construídos e validados** num banco local, pelo caminho das telas: importação oficial,
  composição da Classificação, publicação e curadoria. Cada um foi aplicado pela biblioteca a um
  Edital novo de outra Unidade, sem nenhuma falha estrutural.

| # | Modelo | Edital de referência | Situação |
|---|---|---|---|
| 1 | Ingresso em curso por sorteio, sem reserva de vagas | 58/2026 | Validado com limitações documentadas |
| 2 | Chamada pública com cadastro por sorteio e documentos na convocação | 69/2026 | Validado com limitações documentadas |
| 3 | Ingresso em curso por sorteio, com reserva de vagas e heteroidentificação | 28/2026 | Validado com limitações documentadas |
| 4 | Ingresso em curso por análise de títulos, com reserva de vagas | 154/2025 | Aguardando revisão de domínio |
| 5 | Seleção de bolsistas por títulos e entrevista, com vagas por código | 14/2026 | Validado com limitações documentadas |
| 6 | Cadastro de reserva por títulos, com reserva de vagas por ordem de convocação | 89/2026 | Aguardando revisão de domínio |
| 7 | Cadastro de reserva de professores por títulos e prova de desempenho didático | 114/2026 | Aguardando revisão de domínio |
| 8 | Seleção de bolsista de pesquisa ou extensão por carta e entrevista | 47/2025 | Validado com limitações documentadas |

Os oito cobrem as nove famílias de seleção de pessoas, menos o ingresso por prova (um edital), e
alcançam 195 das 254 publicações do acervo. As quatro famílias que não são seleção para vagas (31
publicações) não têm modelo, porque o GPS não as representa.

## O que precisa de decisão de quem responde pelo produto

1. **A revisão de domínio de três modelos.** O 6 e o 7 dependem de duas perguntas sobre a ordem de
   convocação que o edital não responde (o que acontece depois da última posição; como tratar
   indígenas e quilombolas dentro da lista PPIQ). O 4 depende de como representar a reserva de vagas
   de um polo a um público específico.
2. **Como a biblioteca passa a existir em produção.** Um modelo é um Edital publicado, e Edital
   publicado se oferta ao público. Os oito modelos nativos existem só no banco local; em produção, o
   que se usa hoje é o arquivo-modelo, pela importação, e a curadoria do Edital depois de ofertado.
3. **Se a biblioteca de referência para a Rede Federal vale uma especificação.** Depende de a
   biblioteca viajar entre instalações e de o modelo de referência levar ou não texto. A
   recomendação, com a ordem dos modelos, está no fim do catálogo.

## Por onde ler

| Documento | Para quê |
|---|---|
| [`catalogo.md`](catalogo.md) | **Comece aqui.** A ficha de cada modelo, como escolher, as famílias sem modelo e a recomendação para a Rede Federal |
| [`01-inventario.md`](01-inventario.md) | O acervo, a cobertura e as limitações da coleta |
| [`02-matriz-e-familias.md`](02-matriz-e-familias.md) | A amostra, o que é estável e o que varia, e a taxonomia |
| [`03-editais-de-referencia.md`](03-editais-de-referencia.md) | Por que cada edital de referência, e não outro |
| [`04-extracao-e-modelos.md`](04-extracao-e-modelos.md) | A extração, a verificação independente e a regra de passagem ao modelo |
| [`05-validacao.md`](05-validacao.md) | A construção, as conferências, o resultado e o que não foi feito |
| [`06-lacunas-do-gps.md`](06-lacunas-do-gps.md) | O que o GPS ainda não representa, em sete categorias, com evidência e frequência |
| [`07-disponibilizacao.md`](07-disponibilizacao.md) | Como usar os modelos noutra instalação e como refazer tudo |

## O que há na pasta

| Pasta | Conteúdo |
|---|---|
| `inventario/` | `inventario.csv` e `.json` (uma linha por publicação), `publicacoes-do-portal.json` (a coleta, com todos os links) e `perfil-dos-editais.json` (páginas, resumo e termos de cada PDF) |
| `matriz/` | `leituras.json` (as 53 fichas, com item e trecho) e `matriz-comparativa.csv` |
| `extracoes/` | Os 8 arquivos de extração histórica, no contrato `gps.edital.configuracao/1` |
| `modelos/` | Os 8 arquivos-modelo, no mesmo contrato, prontos para importar |
| `evidencias/verificacao/` | Os 8 relatórios do segundo leitor e as correções aplicadas |
| `evidencias/construcao/` | O que a importação e a publicação de cada Edital-base registraram |
| `evidencias/validacao/` | As conferências da aplicação de cada modelo e a prévia do documento em PDF |
| `evidencias/interface/` | O texto das duas simulações feitas na tela de composição |
| `scripts/` | Os roteiros, do portal ao catálogo; `catalogo.py` é a fonte única do que cada modelo é |

Os PDFs dos editais não estão no repositório: o inventário guarda o endereço e o resumo SHA-256 de
cada um, e o manifesto de cada fonte de extração diz que partes foram unidas.

## Como este trabalho respeitou os limites do pedido

- **Sem mecanismo paralelo.** Nenhum importador, editor ou formato novo. Os roteiros chamam os
  comandos da aplicação que as telas chamam, com um ator para cada passo.
- **Sem produção e sem ato oficial fictício.** Tudo num banco local criado para isto; os roteiros
  exigem o nome do banco e recusam produção. Os Editais-base se dizem base de modelo no título e na
  descrição, e quem os assina é uma autoridade que se diz fictícia.
- **Sem dependência de IA no GPS.** A leitura e a extração usaram IA, como a skill prevê; o que o
  GPS recebe é JSON, que ele valida.
- **Sem regra inventada.** Cada decisão que vai além do edital está no catálogo, com a cláusula que
  a sustenta e a marca do que é do edital, do que é interpretação e do que é exigência do GPS.
- **Sem contornar validação.** Cada recusa do domínio virou ajuste de configuração ou achado.
- **Sem dado de candidato.** Listas de inscritos, resultados e convocações foram contados no
  inventário, e nunca lidos nem transportados.

## Divergência entre documentação e código

Uma só, e pequena: o `ambiguidades.md` do pacote da skill manda registrar a reserva por ordem de
chamada ("1ª vaga AC, 2ª vaga PcD…") como não representável, e desde a `184` o Perfil publica a
sequência de convocação. O contrato da importação não a carrega, mas o domínio a representa — e os
modelos 6 e 7 a usam. Está em [`06-lacunas-do-gps.md`](06-lacunas-do-gps.md), achado C-2.
